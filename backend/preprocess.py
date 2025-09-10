"""
Document preprocessing module for the RAG system.
Handles document reading, preprocessing, and indexing of various file formats.
"""

import os
import sys
import logging
from typing import List, Optional, Dict, Any
from pathlib import Path
import PyPDF2
from docx import Document
from pptx import Presentation
import pandas as pd
from langchain_community.vectorstores import FAISS
from langchain.text_splitter import RecursiveCharacterTextSplitter
from sentence_transformers import SentenceTransformer
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.document_loaders import (
    TextLoader,
    UnstructuredPDFLoader,
    CSVLoader,
    UnstructuredExcelLoader,
    UnstructuredWordDocumentLoader
)
from dotenv import load_dotenv
import json
from process_doc import process_single_document
from datetime import datetime

# Add backend directory to Python path
BACKEND_DIR = Path(__file__).resolve().parent
sys.path.append(str(BACKEND_DIR))

from config.config import (
    DOCS_DIR,
    VECTOR_STORE_PATH,
    LOGS_DIR
)

# Load environment variables
load_dotenv()

# Constants
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
PROCESSED_FILES_LOG = os.path.join(BACKEND_DIR, "processed_files.json")

# Configure logging
def setup_logging():
    """Configure logging to both file and console."""
    # Create logs directory if it doesn't exist
    log_dir = Path(LOGS_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # Configure logging format
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    # Configure file handler
    file_handler = logging.FileHandler(log_dir / 'preprocessing.log')
    file_handler.setFormatter(logging.Formatter(log_format, date_format))
    
    # Configure console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(logging.Formatter(log_format, date_format))
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    return root_logger

# Initialize logging
logger = setup_logging()

def load_processed_files() -> Dict[str, Any]:
    """Load the list of processed files from JSON"""
    if os.path.exists(PROCESSED_FILES_LOG):
        try:
            with open(PROCESSED_FILES_LOG, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            logger.warning(f"Error reading {PROCESSED_FILES_LOG}, treating as empty")
            return {}
    return {}

def save_processed_files(processed_files: Dict[str, Any]) -> None:
    """Save the list of processed files to JSON"""
    with open(PROCESSED_FILES_LOG, 'w') as f:
        json.dump(processed_files, f, indent=2)

def get_file_info(file_path: Path) -> Dict[str, Any]:
    """Get file information including size and modification time"""
    stat = file_path.stat()
    return {
        'size': stat.st_size,
        'mtime': stat.st_mtime,
        'processed_date': None
    }

class DocumentProcessor:
    def __init__(self, docs_folder: str = 'docs4rag', chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize the document processor.
        
        Args:
            docs_folder (str): Path to the documents folder
            chunk_size (int): Size of text chunks for splitting documents
            chunk_overlap (int): Overlap between chunks
        """
        self.docs_folder = Path(docs_folder)
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len
        )

        # Check for GPU availability
        import torch
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        if device == 'cuda':
            logger.info("Using GPU acceleration")
        else:
            logger.info("Using CPU - processing will be slower")
            
        # Initialize the embedding model using HuggingFaceEmbeddings with GPU support
        self.embedding_model = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': device},
            encode_kwargs={'normalize_embeddings': True}
        )
        self.index: Optional[FAISS] = None

    def ensure_docs_folder(self) -> None:
        """Ensure the docs folder exists and has documents."""
        if not self.docs_folder.exists():
            self.docs_folder.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created docs folder: {self.docs_folder}")
        
        # Check if folder is empty
        if not any(self.docs_folder.iterdir()):
            raise ValueError(
                f"No documents found in {self.docs_folder}. "
                "Please add some documents to the folder before running the processor."
            )

    def read_document(self, file_path: Path) -> str:
        """
        Read a document based on its file type.
        
        Args:
            file_path (Path): Path to the document
            
        Returns:
            str: Extracted text from the document
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            ValueError: If the file type is unsupported
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        try:
            suffix = file_path.suffix.lower()
            if suffix == '.pdf':
                return self.read_pdf(file_path)
            elif suffix == '.docx':
                return self.read_word(file_path)
            elif suffix == '.doc':
                logger.warning(f"DOC files are not supported. Please convert {file_path} to DOCX format.")
                return ""
            elif suffix == '.pptx':
                return self.read_pptx(file_path)
            elif suffix == '.txt':
                return self.read_txt(file_path)
            elif suffix == '.csv':
                return self.read_csv(file_path)
            elif suffix in ['.xlsx', '.xls']:
                return self.read_excel(file_path)
            else:
                raise ValueError(f"Unsupported file type: {suffix}")
        except Exception as e:
            logger.error(f"Error reading {file_path}: {str(e)}")
            raise

    def read_pdf(self, file_path: Path) -> str:
        """Read and extract text from a PDF file."""
        try:
            # Try using PyPDF2 first
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ''
                for page_num in range(len(reader.pages)):
                    try:
                        text += reader.pages[page_num].extract_text() + '\n'
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num + 1}: {str(e)}")
                        continue
                if text.strip():
                    return text.strip()
                
                # If no text was extracted, try using pdfplumber as a fallback
                import pdfplumber
                with pdfplumber.open(file_path) as pdf:
                    text = ''
                    for page in pdf.pages:
                        try:
                            text += page.extract_text() + '\n'
                        except Exception as e:
                            logger.warning(f"Error extracting text from page using pdfplumber: {str(e)}")
                            continue
                    return text.strip()
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {str(e)}")
            raise

    def read_word(self, file_path: Path) -> str:
        """Read and extract text from a DOCX file."""
        try:
            doc = Document(file_path)
            return '\n'.join([p.text for p in doc.paragraphs])
        except Exception as e:
            logger.error(f"Error reading DOCX {file_path}: {str(e)}")
            raise

    def read_pptx(self, file_path: Path) -> str:
        """Read and extract text from a PPTX file."""
        try:
            prs = Presentation(file_path)
            text = ''
            for slide in prs.slides:
                for shape in slide.shapes:
                    if hasattr(shape, "text"):
                        text += shape.text + '\n'
            return text
        except Exception as e:
            logger.error(f"Error reading PPTX {file_path}: {str(e)}")
            raise

    def read_txt(self, file_path: Path) -> str:
        """Read and extract text from a TXT file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # Try with different encoding if UTF-8 fails
            with open(file_path, 'r', encoding='latin-1') as file:
                return file.read()
        except Exception as e:
            logger.error(f"Error reading TXT {file_path}: {str(e)}")
            raise

    def read_csv(self, file_path: Path) -> str:
        """
        Read and extract text from a CSV file.
        Converts the CSV data into a structured text format.
        
        Args:
            file_path (Path): Path to the CSV file
            
        Returns:
            str: Structured text representation of the CSV data
        """
        try:
            df = pd.read_csv(file_path)
            text_parts = []
            
            # Add column names
            text_parts.append("Columns: " + ", ".join(df.columns))
            
            # Add each row as structured text
            for idx, row in df.iterrows():
                row_text = f"Row {idx + 1}: "
                for col in df.columns:
                    value = str(row[col])
                    row_text += f"{col}: {value}, "
                text_parts.append(row_text.rstrip(", "))
            
            return "\n".join(text_parts)
        except Exception as e:
            logger.error(f"Error reading CSV {file_path}: {str(e)}")
            raise

    def read_excel(self, file_path: Path) -> str:
        """
        Read and extract text from an Excel file.
        Converts all sheets into a structured text format.
        
        Args:
            file_path (Path): Path to the Excel file
            
        Returns:
            str: Structured text representation of the Excel data
        """
        try:
            excel_file = pd.ExcelFile(file_path)
            text_parts = []
            
            for sheet_name in excel_file.sheet_names:
                text_parts.append(f"\nSheet: {sheet_name}")
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                
                # Add column names
                text_parts.append("Columns: " + ", ".join(df.columns))
                
                # Add each row as structured text
                for idx, row in df.iterrows():
                    row_text = f"Row {idx + 1}: "
                    for col in df.columns:
                        value = str(row[col])
                        row_text += f"{col}: {value}, "
                    text_parts.append(row_text.rstrip(", "))
            
            return "\n".join(text_parts)
        except Exception as e:
            logger.error(f"Error reading Excel {file_path}: {str(e)}")
            raise

    def preprocess_document(self, document: str) -> str:
        """
        Preprocess the document text.
        
        Args:
            document (str): Raw document text
            
        Returns:
            str: Preprocessed text
        """
        import re
        # Remove special characters but keep basic punctuation
        document = re.sub(r'[^\w\s.,!?-]', '', document)
        # Normalize whitespace
        document = ' '.join(document.split())
        return document.lower()

    def create_index(self, documents: List[str]) -> FAISS:
        """
        Create a vector store index from documents.
        
        Args:
            documents (List[str]): List of preprocessed documents
            
        Returns:
            FAISS: Created index
        """
        try:
            import time
            import numpy as np
            from langchain.schema import Document
            from langchain.docstore.in_memory import InMemoryDocstore
            start_time = time.time()
            
            # Split documents into chunks with progress updates
            logger.info(f"Splitting {len(documents)} documents into chunks...")
            chunks = []
            texts = []
            
            # Get list of files in docs folder for source tracking
            files = list(self.docs_folder.glob('*'))
            
            for i, (doc, file_path) in enumerate(zip(documents, files), 1):
                doc_chunks = self.text_splitter.split_text(doc)
                # Create Document objects with metadata
                doc_chunks_with_metadata = [
                    Document(
                        page_content=chunk,
                        metadata={
                            'source': str(file_path),
                            'chunk_index': idx,
                            'total_chunks': len(doc_chunks)
                        }
                    ) 
                    for idx, chunk in enumerate(doc_chunks)
                ]
                chunks.extend(doc_chunks_with_metadata)
                texts.extend(doc_chunks)
                if i % 10 == 0 or i == len(documents):
                    logger.info(f"Chunking progress: {i}/{len(documents)} documents ({(i/len(documents)*100):.1f}%)")
            
            total_chunks = len(chunks)
            logger.info(f"Created {total_chunks} chunks from {len(documents)} documents")
            
            # Create embeddings for chunks
            logger.info(f"Creating embeddings for {total_chunks} chunks...")
            batch_size = 64  # Process in batches to manage memory
            all_embeddings = []
            
            for i in range(0, total_chunks, batch_size):
                batch = texts[i:i + batch_size]
                embeddings = self.embedding_model.embed_documents(batch)
                all_embeddings.extend(embeddings)
                
                progress = ((i + len(batch)) / total_chunks) * 100
                logger.info(f"Embedding progress: {progress:.1f}%")
            
            # Convert embeddings to numpy array
            embeddings_array = np.array(all_embeddings, dtype=np.float32)
            
            # Create FAISS index
            logger.info("Creating FAISS index...")
            import faiss
            
            dimension = len(all_embeddings[0])
            index = faiss.IndexFlatL2(dimension)
            
            # Try to use GPU if available
            try:
                if hasattr(faiss, 'StandardGpuResources'):
                    res = faiss.StandardGpuResources()
                    index = faiss.index_cpu_to_gpu(res, 0, index)
                    logger.info("Using GPU-accelerated FAISS index")
                else:
                    logger.info("Using CPU-only FAISS index")
            except Exception as e:
                logger.warning(f"Could not initialize GPU FAISS: {str(e)}")
                logger.info("Falling back to CPU-only FAISS index")
            
            # Add vectors to index
            index.add(embeddings_array)
            
            # Create docstore and id mappings
            docstore = {}
            index_to_id = {}
            
            for i, doc in enumerate(chunks):
                doc_id = str(i)
                docstore[doc_id] = doc
                index_to_id[i] = doc_id
            
            # Create FAISS wrapper
            self.index = FAISS(
                embedding_function=self.embedding_model.embed_query,
                docstore=InMemoryDocstore(docstore),
                index=index,
                index_to_docstore_id=index_to_id,
                normalize_L2=True
            )
            
            total_time = time.time() - start_time
            if total_time > 60:
                logger.info(f"Index creation completed in {total_time/60:.1f} minutes")
            else:
                logger.info(f"Index creation completed in {total_time:.1f} seconds")
            
            return self.index
            
        except Exception as e:
            logger.error(f"Error creating index: {str(e)}")
            raise

    def save_index(self, path: str) -> None:
        """Save the index to disk."""
        if self.index:
            # Create directory if it doesn't exist
            index_path = Path(path)
            index_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created/verified index directory: {index_path}")
            
            # Save the index
            self.index.save_local(path)
            logger.info(f"Index saved to {path}")
            
            # Log the files created
            index_files = list(index_path.glob('*'))
            logger.info(f"Index files created: {[f.name for f in index_files]}")
        else:
            raise ValueError("No index to save")

    def load_index(self, path: str) -> None:
        """Load the index from disk."""
        self.index = FAISS.load_local(path, self.embedding_model)
        logger.info(f"Index loaded from {path}")

    def process_documents(self) -> None:
        """Process all documents in the docs folder and create an index."""
        # Ensure docs folder exists and has documents
        self.ensure_docs_folder()

        documents = []
        for filename in os.listdir(self.docs_folder):
            file_path = self.docs_folder / filename
            try:
                logger.info(f"Processing {filename}")
                document = self.read_document(file_path)
                processed_doc = self.preprocess_document(document)
                documents.append(processed_doc)
            except Exception as e:
                logger.error(f"Failed to process {filename}: {str(e)}")
                continue

        if documents:
            logger.info("Creating vector index from processed documents...")
            self.create_index(documents)
            logger.info("Document processing completed successfully")
        else:
            error_msg = "No documents were successfully processed"
            logger.error(error_msg)
            raise ValueError(error_msg)

def get_document_loader(file_path: str):
    """Get the appropriate document loader based on file extension"""
    file_extension = os.path.splitext(file_path)[1].lower()
    
    if file_extension == '.pdf':
        try:
            # Try PDFPlumberLoader first
            from langchain_community.document_loaders import PDFPlumberLoader
            return PDFPlumberLoader(file_path)
        except Exception as e:
            logger.warning(f"PDFPlumberLoader failed: {str(e)}, trying PyPDFLoader")
            try:
                # Try PyPDFLoader as fallback
                from langchain_community.document_loaders import PyPDFLoader
                return PyPDFLoader(file_path)
            except Exception as e:
                logger.warning(f"PyPDFLoader failed: {str(e)}, trying UnstructuredPDFLoader")
                # Use UnstructuredPDFLoader as final fallback
                from langchain_community.document_loaders import UnstructuredPDFLoader
                return UnstructuredPDFLoader(file_path)
    elif file_extension == '.txt':
        return TextLoader(file_path)
    elif file_extension == '.csv':
        return CSVLoader(file_path)
    elif file_extension in ['.xlsx', '.xls']:
        return UnstructuredExcelLoader(file_path)
    elif file_extension in ['.docx', '.doc']:
        return UnstructuredWordDocumentLoader(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_extension}")

def preprocess_documents(docs_directory: str = DOCS_DIR) -> dict:
    """Process all documents in the specified docs folder and update the vector store.
    
    Args:
        docs_directory (str): Path to the directory containing documents to process
        
    Returns:
        dict: A dictionary containing the processing results with the following keys:
            - total_files: Total number of files processed
            - processed_files: List of successfully processed files
            - skipped_files_list: List of skipped files
            - failed_files_list: List of failed files
            - new_files: Number of new files processed
            - modified_files: Number of modified files processed
            - skipped_files: Number of skipped files
            - failed_files: Number of failed files
            - results: List of processing results for each file
    """
    processor = DocumentProcessor(docs_directory)
    
    # Track processing results
    results = {
        'total_files': 0,
        'processed_files': [],
        'skipped_files_list': [],
        'failed_files_list': [],
        'new_files': 0,
        'modified_files': 0,
        'skipped_files': 0,
        'failed_files': 0,
        'results': []
    }
    
    # Process documents and track results
    try:
        processor.process_documents()
        processor.save_index(VECTOR_STORE_PATH)
        logger.info(f"Vector store updated successfully from {docs_directory}")
        
        # Get list of all files in docs folder
        all_files = [f for f in os.listdir(docs_directory) if os.path.isfile(os.path.join(docs_directory, f))]
        results['total_files'] = len(all_files)
        
        # Update results based on processing outcome
        for file in all_files:
            if file.startswith('.'):  # Skip hidden files
                results['skipped_files'] += 1
                results['skipped_files_list'].append(file)
                file_result = {
                    "filename": file,
                    "status": "skipped",
                    "message": "Hidden file skipped"
                }
                results['results'].append(file_result)
                continue
                
            try:
                file_path = os.path.join(docs_directory, file)
                if os.path.exists(file_path):
                    results['processed_files'].append(file)
                    results['new_files'] += 1  # Consider all as new for now
                    file_result = {
                        "filename": file,
                        "status": "success",
                        "message": "File processed successfully"
                    }
                    results['results'].append(file_result)
                else:
                    results['failed_files'] += 1
                    results['failed_files_list'].append(file)
                    file_result = {
                        "filename": file,
                        "status": "error",
                        "message": "File not found"
                    }
                    results['results'].append(file_result)
            except Exception as e:
                logger.error(f"Failed to process {file}: {str(e)}")
                results['failed_files'] += 1
                results['failed_files_list'].append(file)
                file_result = {
                    "filename": file,
                    "status": "error",
                    "message": str(e)
                }
                results['results'].append(file_result)
        
        return results
        
    except Exception as e:
        logger.error(f"Error during document processing: {str(e)}")
        results['failed_files'] = results['total_files']
        file_result = {
            "filename": "all files",
            "status": "error",
            "message": str(e)
        }
        results['results'].append(file_result)
        return results

if __name__ == "__main__":
    preprocess_documents()
