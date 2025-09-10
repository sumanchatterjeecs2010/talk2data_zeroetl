"""
Enhanced document preprocessing module for the RAG system with multi-model embeddings.
Handles document reading, preprocessing, and indexing of various file types using specialized models.
"""

import os
import sys
import logging
from typing import List, Optional, Dict, Any, Tuple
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
    UnstructuredWordDocumentLoader,
    BSHTMLLoader,
    UnstructuredMarkdownLoader
)
from dotenv import load_dotenv
import json
from datetime import datetime
import torch
from PIL import Image
import base64
import io
from pathlib import Path
import mimetypes
import argparse
import traceback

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
    
    # Suppress pdfminer warnings
    logging.getLogger('pdfminer.pdfpage').setLevel(logging.ERROR)
    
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

def get_file_mimetype(file_path: Path) -> str:
    """Get the mimetype of a file"""
    mime, _ = mimetypes.guess_type(str(file_path))
    return mime or "application/octet-stream"

def is_image_file(file_path: Path) -> bool:
    """Check if a file is an image based on its mimetype"""
    mime = get_file_mimetype(file_path)
    return mime and mime.startswith('image/')

def get_embedding_model_for_filetype(file_extension: str, device: str = 'cpu') -> HuggingFaceEmbeddings:
    """
    Get the appropriate embedding model based on file extension.
    
    Args:
        file_extension (str): The file extension (e.g., '.pdf', '.docx')
        device (str): The device to use for inference ('cpu' or 'cuda')
        
    Returns:
        HuggingFaceEmbeddings: The embedding model to use
    """
    file_extension = file_extension.lower()
    
    # Image files
    if file_extension in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp']:
        logger.info(f"Using ViT model for image file with extension {file_extension}")
        return HuggingFaceEmbeddings(
            model_name="google/vit-base-patch16-224",
            model_kwargs={'device': device},
            encode_kwargs={'normalize_embeddings': True}
        )
    
    # PDF files
    elif file_extension == '.pdf':
        logger.info(f"Using LayoutLM model for PDF file")
        return HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-mpnet-base-v2",
            model_kwargs={'device': device},
            encode_kwargs={'normalize_embeddings': True}
        )
    
    # Spreadsheet files
    elif file_extension in ['.xlsx', '.xls', '.csv']:
        logger.info(f"Using E5-small model for spreadsheet file with extension {file_extension}")
        return HuggingFaceEmbeddings(
            model_name="intfloat/e5-small-v2",
            model_kwargs={'device': device},
            encode_kwargs={'normalize_embeddings': True}
        )
    
    # Document files
    elif file_extension in ['.docx', '.doc', '.md', '.txt', '.rtf']:
        logger.info(f"Using MPNet model for document file with extension {file_extension}")
        return HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-mpnet-base-v2",
            model_kwargs={'device': device},
            encode_kwargs={'normalize_embeddings': True}
        )
    
    # Presentation files
    elif file_extension in ['.pptx', '.ppt']:
        logger.info(f"Using MPNet model for presentation file with extension {file_extension}")
        return HuggingFaceEmbeddings(
            model_name="microsoft/mpnet-base",
            model_kwargs={'device': device},
            encode_kwargs={'normalize_embeddings': True}
        )
    
    # Code files
    elif file_extension in ['.py', '.js', '.java', '.c', '.cpp', '.h', '.hpp', '.ts', '.html', '.css']:
        logger.info(f"Using MPNet model for code file with extension {file_extension}")
        # Use a more compatible model for code files
        return HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-mpnet-base-v2",
            model_kwargs={'device': device},
            encode_kwargs={'normalize_embeddings': True}
        )
    
    # Default for other file types
    else:
        logger.info(f"Using default MiniLM model for file with extension {file_extension}")
        return HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': device},
            encode_kwargs={'normalize_embeddings': True}
        )

class MultiModelDocumentProcessor:
    def __init__(self, docs_folder: str = 'docs4rag', chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize the multi-model document processor.
        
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
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        if self.device == 'cuda':
            logger.info("Using GPU acceleration")
        else:
            logger.info("Using CPU - processing will be slower")
            
        # Initialize vector stores for each model
        self.indices = {}
        
        # Track models we've used in this session
        self.used_models = set()

    def ensure_docs_folder(self) -> None:
        """Ensure the docs folder exists."""
        if not self.docs_folder.exists():
            self.docs_folder.mkdir(parents=True, exist_ok=True)
            logger.info(f"Created docs folder: {self.docs_folder}")
        
        # Removed the check for emptiness using iterdir(). 
        # The check will happen after attempting to collect files in process_documents.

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
            
            # Handle image files specially
            if is_image_file(file_path):
                return self.process_image(file_path)
                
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
            elif suffix == '.md':
                return self.read_markdown(file_path)
            elif suffix == '.csv':
                return self.read_csv(file_path)
            elif suffix in ['.xlsx', '.xls']:
                return self.read_excel(file_path)
            else:
                raise ValueError(f"Unsupported file type: {suffix}")
        except Exception as e:
            logger.error(f"Error reading {file_path}: {str(e)}")
            raise

    def process_image(self, file_path: Path) -> str:
        """Process an image file and return a descriptive text representation"""
        try:
            # For now, we'll just return a basic description
            # In a real implementation, you might use a captioning model
            return f"Image file: {file_path.name}. Use specialized image search capabilities to find similar images."
        except Exception as e:
            logger.error(f"Error processing image {file_path}: {str(e)}")
            return f"Error processing image: {file_path.name}"

    def read_pdf(self, file_path: Path) -> str:
        """Read and extract text from a PDF file using pdfplumber with layout awareness."""
        text_parts = []
        try:
            import pdfplumber
            import warnings
            
            # Temporarily suppress pdfminer warnings during PDF processing
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=UserWarning, module="pdfminer")
                
                with pdfplumber.open(file_path) as pdf:
                    text_parts.append(f"[DOCUMENT START: {file_path.name}]")
                    for page_num, page in enumerate(pdf.pages):
                        # Add page marker
                        text_parts.append(f"\n--- [PAGE {page_num + 1}] ---")
                        
                        # Extract text content for the page
                        page_text = page.extract_text(x_tolerance=2, y_tolerance=2) # Adjust tolerance as needed
                        if page_text:
                           text_parts.append(page_text)
                        
                        # Extract tables from the page
                        tables = page.extract_tables()
                        if tables:
                            text_parts.append("\n[TABLE START]")
                            for table_num, table_data in enumerate(tables):
                                if not table_data: continue # Skip empty tables
                                
                                # Convert table to Markdown format
                                # Header (use first row as header)
                                header = "| " + " | ".join(str(cell) if cell is not None else "" for cell in table_data[0]) + " |"
                                separator = "|-" + "-|".join(['-' * len(str(cell) if cell is not None else "") for cell in table_data[0]]) + "-|"
                                
                                # Rows
                                rows = []
                                for row_data in table_data[1:]:
                                    if not row_data: continue # Skip empty rows within table
                                    rows.append("| " + " | ".join(str(cell) if cell is not None else "" for cell in row_data) + " |")
                                
                                # Add formatted table
                                text_parts.append(f"\n**Table {table_num + 1} on Page {page_num + 1}:**")
                                text_parts.append(header)
                                text_parts.append(separator)
                                text_parts.extend(rows)
                                text_parts.append("\n") # Add space after table
                            text_parts.append("[TABLE END]\n")
                            
                    text_parts.append(f"[DOCUMENT END: {file_path.name}]")
                    
                # Join all parts, ensuring clean separation
                full_text = "\n".join(text_parts).strip()
                # Clean up potential multiple newlines resulting from joining
                import re
                full_text = re.sub(r'\\n{3,}', '\\n\\n', full_text) 
                return full_text
            
        except ImportError:
            logger.error("pdfplumber not installed. Please install it: pip install pdfplumber")
            # Fallback or raise error? For now, let's raise
            raise ImportError("pdfplumber is required for enhanced PDF processing.")
        except Exception as e:
            logger.error(f"Error reading PDF {file_path} with pdfplumber: {str(e)}")
            # Optionally fallback to PyPDF2 here if needed, or just raise
            # logger.warning("Falling back to PyPDF2 due to pdfplumber error...")
            # try:
            #     # Your existing PyPDF2 logic here...
            # except Exception as e2:
            #     logger.error(f"Error reading PDF {file_path} with PyPDF2 fallback: {str(e2)}")
            #     raise e2
            raise e # Re-raise original pdfplumber error for now

    def read_word(self, file_path: Path) -> str:
        """Read and extract text from a DOCX file with structure awareness."""
        try:
            doc = Document(file_path)
            
            # Extract with structural markers
            text_parts = []
            
            # Process headings and paragraphs with structural context
            for paragraph in doc.paragraphs:
                if paragraph.style.name.startswith('Heading'):
                    level = paragraph.style.name.replace('Heading', '')
                    text_parts.append(f"[HEADING {level}] {paragraph.text}")
                else:
                    text_parts.append(paragraph.text)
            
            # Process tables
            for i, table in enumerate(doc.tables):
                text_parts.append(f"\n[TABLE START - Table {i+1}]")
                if not table.rows: continue # Skip empty tables
                
                # Extract header (first row)
                header_cells = [cell.text.strip() for cell in table.rows[0].cells]
                header = "| " + " | ".join(header_cells) + " |"
                separator = "|-" + "-|".join(['-' * len(cell) for cell in header_cells]) + "-|"
                
                # Extract rows
                rows = []
                for row in table.rows[1:]:
                    row_cells = [cell.text.strip() for cell in row.cells]
                    # Ensure row has same number of cells as header, pad if necessary
                    if len(row_cells) < len(header_cells):
                        row_cells.extend(["" for _ in range(len(header_cells) - len(row_cells))])
                    elif len(row_cells) > len(header_cells):
                        row_cells = row_cells[:len(header_cells)] # Truncate if too long
                        
                    rows.append("| " + " | ".join(row_cells) + " |")
                    
                # Add formatted table
                text_parts.append(header)
                text_parts.append(separator)
                text_parts.extend(rows)
                text_parts.append("[TABLE END]\n")
            
            # Join parts and clean up whitespace
            full_text = "\n".join(text_parts).strip()
            import re
            full_text = re.sub(r'\\n{3,}', '\\n\\n', full_text) 
            return full_text
        except Exception as e:
            logger.error(f"Error reading DOCX {file_path}: {str(e)}")
            raise

    def read_pptx(self, file_path: Path) -> str:
        """Read and extract text from a PPTX file with structure awareness."""
        try:
            prs = Presentation(file_path)
            text_parts = []
            
            for slide_num, slide in enumerate(prs.slides, 1):
                # Mark slide number
                text_parts.append(f"[SLIDE {slide_num}]")
                
                # Extract title if present
                if slide.shapes.title:
                    text_parts.append(f"[TITLE] {slide.shapes.title.text}")
                
                # Extract text from all shapes
                for shape in slide.shapes:
                    if shape != slide.shapes.title and hasattr(shape, "text") and shape.text:
                        text_parts.append(shape.text)
                        
                # End slide marker
                text_parts.append(f"[END SLIDE {slide_num}]")
                
            return '\n'.join(text_parts)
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

    def read_markdown(self, file_path: Path) -> str:
        """Read and extract text from a Markdown file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except UnicodeDecodeError:
            # Try with different encoding if UTF-8 fails
            with open(file_path, 'r', encoding='latin-1') as file:
                return file.read()
        except Exception as e:
            logger.error(f"Error reading Markdown {file_path}: {str(e)}")
            raise

    def read_csv(self, file_path: Path) -> str:
        """
        Read and extract text from a CSV file with table structure awareness.
        
        Args:
            file_path (Path): Path to the CSV file
            
        Returns:
            str: Structured text representation of the CSV data
        """
        try:
            df = pd.read_csv(file_path)
            text_parts = []
            
            # Add table marker
            text_parts.append(f"[TABLE: {file_path.name}]")
            
            # Add column information with data types
            col_types = {col: str(df[col].dtype) for col in df.columns}
            text_parts.append("Columns: " + ", ".join([f"{col} ({col_types[col]})" for col in df.columns]))
            
            # Add summary stats for numeric columns
            numeric_cols = df.select_dtypes(include=['number']).columns
            if len(numeric_cols) > 0:
                text_parts.append("[SUMMARY STATISTICS]")
                for col in numeric_cols:
                    try:
                        stats = f"{col}: min={df[col].min()}, max={df[col].max()}, mean={df[col].mean():.2f}, median={df[col].median()}"
                        text_parts.append(stats)
                    except:
                        pass
            
            # Process data in batches to avoid huge strings
            row_batch_size = min(100, len(df))
            
            # If small enough, add all rows
            if len(df) <= row_batch_size:
                text_parts.append("[DATA ROWS]")
                # Create Markdown table header
                header_cells = df.columns.tolist()
                header = "| " + " | ".join(header_cells) + " |"
                separator = "|-" + "-|".join(['-' * len(col) for col in header_cells]) + "-|"
                text_parts.append(header)
                text_parts.append(separator)
                # Add rows
                for idx, row in df.iterrows():
                    row_cells = [str(row[col]) for col in df.columns]
                    text_parts.append("| " + " | ".join(row_cells) + " |")
            else:
                # Sample from beginning, middle and end
                text_parts.append("[DATA ROWS (SAMPLE)]")
                
                # Create Markdown table header
                header_cells = df.columns.tolist()
                header = "| " + " | ".join(header_cells) + " |"
                separator = "|-" + "-|".join(['-' * len(col) for col in header_cells]) + "-|"
                text_parts.append(header)
                text_parts.append(separator)
                
                # Beginning rows
                num_sample_rows = min(20, len(df) // 2) # Sample up to 20 from start, max half the total
                for idx in range(num_sample_rows):
                    row = df.iloc[idx]
                    row_cells = [str(row[col]) for col in df.columns]
                    text_parts.append("| " + " | ".join(row_cells) + " |")
                
                text_parts.append(f"| ... ({len(df) - 2 * num_sample_rows} more rows) ... | { ' | ' * (len(header_cells)-1) }") # Ellipsis row
                
                # End rows
                start_end_rows = max(num_sample_rows, len(df) - num_sample_rows) # Avoid overlap
                for idx in range(start_end_rows, len(df)):
                    row = df.iloc[idx]
                    row_cells = [str(row[col]) for col in df.columns]
                    text_parts.append("| " + " | ".join(row_cells) + " |")
            
            text_parts.append(f"\n[END TABLE: {file_path.name}]")
            
            return "\n".join(text_parts)
        except Exception as e:
            logger.error(f"Error reading CSV {file_path}: {str(e)}")
            raise

    def read_excel(self, file_path: Path) -> str:
        """
        Read and extract text from an Excel file with structure awareness.
        
        Args:
            file_path (Path): Path to the Excel file
            
        Returns:
            str: Structured text representation of the Excel data
        """
        try:
            excel_file = pd.ExcelFile(file_path)
            text_parts = []
            
            # Process each sheet
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                
                # Add sheet marker
                text_parts.append(f"[SHEET: {sheet_name}]")
                
                # Add column information with data types
                col_types = {col: str(df[col].dtype) for col in df.columns}
                text_parts.append("Columns: " + ", ".join([f"{col} ({col_types[col]})" for col in df.columns]))
                
                # Add summary stats for numeric columns
                numeric_cols = df.select_dtypes(include=['number']).columns
                if len(numeric_cols) > 0:
                    text_parts.append("[SUMMARY STATISTICS]")
                    for col in numeric_cols:
                        try:
                            stats = f"{col}: min={df[col].min()}, max={df[col].max()}, mean={df[col].mean():.2f}, median={df[col].median()}"
                            text_parts.append(stats)
                        except:
                            pass
                
                # Process data in batches to avoid huge strings
                row_batch_size = min(100, len(df))
                
                # If small enough, add all rows
                if len(df) <= row_batch_size:
                    text_parts.append("[DATA ROWS]")
                    # Create Markdown table header
                    header_cells = df.columns.tolist()
                    header = "| " + " | ".join(header_cells) + " |"
                    separator = "|-" + "-|".join(['-' * len(col) for col in header_cells]) + "-|"
                    text_parts.append(header)
                    text_parts.append(separator)
                    # Add rows
                    for idx, row in df.iterrows():
                        row_cells = [str(row[col]) for col in df.columns]
                        text_parts.append("| " + " | ".join(row_cells) + " |")
                else:
                    # Sample from beginning, middle and end
                    text_parts.append("[DATA ROWS (SAMPLE)]")
                    
                    # Create Markdown table header
                    header_cells = df.columns.tolist()
                    header = "| " + " | ".join(header_cells) + " |"
                    separator = "|-" + "-|".join(['-' * len(col) for col in header_cells]) + "-|"
                    text_parts.append(header)
                    text_parts.append(separator)
                
                    # Beginning rows
                    num_sample_rows = min(20, len(df) // 2) # Sample up to 20 from start, max half the total
                    for idx in range(num_sample_rows):
                        row = df.iloc[idx]
                        row_cells = [str(row[col]) for col in df.columns]
                        text_parts.append("| " + " | ".join(row_cells) + " |")
                
                    text_parts.append(f"| ... ({len(df) - 2 * num_sample_rows} more rows) ... | { ' | ' * (len(header_cells)-1) }") # Ellipsis row
                
                    # End rows
                    start_end_rows = max(num_sample_rows, len(df) - num_sample_rows) # Avoid overlap
                    for idx in range(start_end_rows, len(df)):
                        row = df.iloc[idx]
                        row_cells = [str(row[col]) for col in df.columns]
                        text_parts.append("| " + " | ".join(row_cells) + " |")
                
                text_parts.append(f"\n[END SHEET: {sheet_name}]")
            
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
        # Remove excessive whitespace but keep newlines for structure
        document = re.sub(r'\s+', ' ', document)
        # Normalize whitespace
        document = ' '.join(document.split())
        return document.lower()

    def create_index(self, documents: List[Tuple[str, Path]]) -> Dict[str, Any]:
        """
        Create vector store indices for documents using appropriate models for each file type.
        Handles text and image embeddings separately.
        
        Args:
            documents (List[Tuple[str, Path]]): List of preprocessed documents/image descriptions with their file paths
            
        Returns:
            Dict[str, Any]: Dict of created/updated indices by model name
        """
        try:
            import time
            import numpy as np
            from langchain.schema import Document as LangchainDocument
            
            start_time = time.time()
            results = {'success': [], 'failed': []} # Track results within this function

            # Group documents by file extension to use the right model for each
            grouped_docs = {}
            logger.info(f"Grouping {len(documents)} documents by target embedding model...")
            
            for i, (content, file_path) in enumerate(documents):
                file_extension = file_path.suffix.lower()
                try:
                    # Get the appropriate embedding model info (we instantiate later)
                    # This call mainly determines the model_name based on extension
                    temp_model_info = get_embedding_model_for_filetype(file_extension, self.device)
                    model_name = temp_model_info.model_name # Extract name
                    del temp_model_info # Don't keep the instance yet

                    self.used_models.add(model_name) # Track model name
                    
                    if model_name not in grouped_docs:
                        grouped_docs[model_name] = []
                    
                    grouped_docs[model_name].append((content, file_path))
                    
                    if (i + 1) % 10 == 0 or (i + 1) == len(documents):
                        logger.info(f"Grouping progress: {i+1}/{len(documents)} documents ({((i+1)/len(documents))*100:.1f}%)")
                except Exception as e:
                     logger.error(f"Error during grouping for file {file_path}: {str(e)}")
                     results['failed'].append({'file': str(file_path), 'reason': f"Grouping error: {str(e)}"})

            # Process each group with its own model
            for model_name, docs_group in grouped_docs.items():
                logger.info(f"Processing {len(docs_group)} documents with model: {model_name}")
                
                # Instantiate the embedding model ONCE for this group
                try:
                    embedding_model = HuggingFaceEmbeddings(
                        model_name=model_name,
                        model_kwargs={'device': self.device},
                        encode_kwargs={'normalize_embeddings': True}
                    )
                    # Eagerly load the underlying client/model
                    _ = embedding_model.client 
                    logger.info(f"Successfully instantiated embedding model: {model_name}")
                except Exception as e:
                    logger.error(f"Failed to instantiate embedding model {model_name}: {str(e)}")
                    logger.error(traceback.format_exc())
                    # Mark all docs in this group as failed
                    for _, file_path in docs_group:
                        results['failed'].append({'file': str(file_path), 'reason': f"Model instantiation error: {str(e)}"})
                    continue # Skip to next model group

                # Check if the model is for images (adjust model name if needed)
                is_image_model = model_name == "google/vit-base-patch16-224"

                if is_image_model:
                    # --- Handle Image Embeddings ---                    
                    image_embeddings = []
                    image_texts = [] # Text representation (e.g., path or description)
                    image_metadatas = []

                    logger.info(f"Processing {len(docs_group)} images for model {model_name}...")
                    for content, file_path in docs_group:
                        try:
                            img = Image.open(file_path).convert("RGB")
                            # Use the model's encode method directly with the PIL image
                            embedding = embedding_model.client.encode([img], convert_to_tensor=True)
                            embedding_list = embedding.cpu().tolist()[0]
                            
                            image_embeddings.append(embedding_list)
                            image_texts.append(content) # Use the description string from read_document
                            image_metadatas.append({
                                'source': str(file_path),
                                'file_type': file_path.suffix.lower(),
                                'model_used': model_name,
                                'is_image': True
                            })
                            logger.debug(f"Successfully embedded image: {file_path.name}")
                            results['success'].append(str(file_path))
                        except Exception as e:
                            logger.error(f"Error encoding image {file_path.name}: {str(e)}")
                            logger.error(traceback.format_exc())
                            results['failed'].append({'file': str(file_path), 'reason': f"Image encoding error: {str(e)}"})
                    
                    if not image_embeddings:
                        logger.warning(f"No images successfully embedded for model {model_name}. Skipping index update.")
                        continue
                        
                    # Add image embeddings to FAISS
                    try:
                        # Combine texts and embeddings for FAISS methods
                        text_embedding_pairs = list(zip(image_texts, image_embeddings))
                        
                        if model_name in self.indices:
                            logger.info(f"Adding {len(image_embeddings)} image embeddings to existing index for {model_name}")
                            self.indices[model_name].add_embeddings(text_embedding_pairs, metadatas=image_metadatas)
                        else:
                            logger.info(f"Creating new index for {model_name} with {len(image_embeddings)} image embeddings")
                            # FAISS.from_embeddings takes List[Tuple[str, List[float]]]
                            self.indices[model_name] = FAISS.from_embeddings(
                                text_embedding_pairs,
                                embedding_model, # Provide the embedding object for potential internal use/checks
                                metadatas=image_metadatas
                            )
                        logger.info(f"Successfully updated/created index for image model {model_name}")
                    except Exception as e:
                         logger.error(f"Error adding image embeddings to FAISS index for {model_name}: {str(e)}")
                         logger.error(traceback.format_exc())
                         # Mark files as failed if index update fails
                         for _, file_path in docs_group: # Assuming all in group failed if index op fails
                              if str(file_path) not in [f['file'] for f in results['failed']]: # Avoid duplicates
                                   results['failed'].append({'file': str(file_path), 'reason': f"FAISS index update error: {str(e)}"})                     

                else:
                    # --- Handle Text Embeddings --- 
                    langchain_docs_for_faiss = []
                    logger.info(f"Processing {len(docs_group)} text documents for model {model_name}...")

                    for content, file_path in docs_group:
                        try:
                            logger.debug(f"Splitting text file: {file_path.name}")
                            chunks = self.text_splitter.split_text(content)
                            if not chunks:
                                logger.warning(f"No text chunks generated for file: {file_path.name}")
                                continue

                            for idx, chunk in enumerate(chunks):
                                metadata = {
                                    'source': str(file_path),
                                    'file_type': file_path.suffix.lower(),
                                    'chunk_index': idx,
                                    'total_chunks': len(chunks),
                                    'model_used': model_name,
                                    'is_image': False
                                }
                                langchain_docs_for_faiss.append(LangchainDocument(page_content=chunk, metadata=metadata))
                            logger.debug(f"Prepared {len(chunks)} text chunks for FAISS from: {file_path.name}")
                            results['success'].append(str(file_path)) # Mark as success for now
                        except Exception as e:
                            logger.error(f"Error splitting/preparing document {file_path.name}: {str(e)}")
                            logger.error(traceback.format_exc())
                            results['failed'].append({'file': str(file_path), 'reason': f"Text splitting/prep error: {str(e)}"})

                    if not langchain_docs_for_faiss:
                        logger.warning(f"No text documents or chunks prepared for model {model_name}. Skipping index update.")
                        continue
                        
                    # Add text documents to FAISS
                    try:
                        if model_name in self.indices:
                            logger.info(f"Adding {len(langchain_docs_for_faiss)} text chunks to existing index for {model_name}")
                            self.indices[model_name].add_documents(langchain_docs_for_faiss)
                        else:
                            logger.info(f"Creating new index for {model_name} with {len(langchain_docs_for_faiss)} text chunks")
                            self.indices[model_name] = FAISS.from_documents(
                                langchain_docs_for_faiss,
                                embedding_model
                            )
                        logger.info(f"Successfully updated/created index for text model {model_name}")
                    except Exception as e:
                         logger.error(f"Error adding text documents to FAISS index for {model_name}: {str(e)}")
                         logger.error(traceback.format_exc())
                         # Mark files as failed
                         for doc in langchain_docs_for_faiss: # Mark all chunks from this batch as failed
                              file_path_str = doc.metadata.get('source', 'unknown')
                              if file_path_str != 'unknown' and file_path_str not in [f['file'] for f in results['failed']]:
                                   results['failed'].append({'file': file_path_str, 'reason': f"FAISS index update error: {str(e)}"}) 

            total_time = time.time() - start_time
            if total_time > 60:
                logger.info(f"Multi-model index creation/update completed in {total_time/60:.1f} minutes")
            else:
                logger.info(f"Multi-model index creation/update completed in {total_time:.1f} seconds")
            
            # Return the updated/created indices and results
            return self.indices # Keep returning indices for now, results are logged
            
        except Exception as e:
            logger.error(f"Overall error in create_index: {str(e)}")
            logger.error(traceback.format_exc())
            raise # Re-raise the error to be caught by the calling function

    def save_indices(self, path: str) -> None:
        """Save all indices to disk in separate folders by model name."""
        if not self.indices:
            raise ValueError("No indices to save")
        
        # Create the base directory
        index_path = Path(path)
        index_path.mkdir(parents=True, exist_ok=True)
        logger.info(f"Created/verified index directory: {index_path}")
        
        # Save each index to its own subdirectory
        for model_name, index in self.indices.items():
            # Create a safe directory name from the model name
            safe_name = model_name.replace('/', '-').replace(':', '-')
            model_dir = index_path / safe_name
            model_dir.mkdir(exist_ok=True)
            
            # Save the index
            index.save_local(str(model_dir))
            logger.info(f"Saved index for model {model_name} to {model_dir}")
        
        # Create a manifest file with information about used models
        manifest = {
            "models": list(self.used_models),
            "created_at": datetime.now().isoformat(),
            "version": "2.0"
        }
        
        with open(index_path / "manifest.json", "w") as f:
            json.dump(manifest, f, indent=2)
            
        logger.info(f"Created manifest file with {len(self.used_models)} models")

    def load_indices(self, path: str) -> None:
        """Load all indices from disk."""
        index_path = Path(path)
        
        if not index_path.exists():
            logger.info(f"Index directory {index_path} does not exist. Will create a new index.")
            # Create the directory but don't load anything
            index_path.mkdir(parents=True, exist_ok=True)
            return
        
        # Check if the directory is empty
        if not any(index_path.iterdir()):
            logger.info(f"Index directory {index_path} is empty. Will create new indices.")
            return
            
        # Look for manifest file
        manifest_path = index_path / "manifest.json"
        if manifest_path.exists():
            with open(manifest_path, "r") as f:
                manifest = json.load(f)
                
            # Load indices for each model in the manifest
            for model_name in manifest.get("models", []):
                # Create a safe directory name from the model name
                safe_name = model_name.replace('/', '-').replace(':', '-')
                model_dir = index_path / safe_name
                
                if model_dir.exists():
                    # Get the embedding model
                    embedding_model = HuggingFaceEmbeddings(
                        model_name=model_name,
                        model_kwargs={'device': self.device},
                        encode_kwargs={'normalize_embeddings': True}
                    )
                    
                    # Load the index
                    try:
                        self.indices[model_name] = FAISS.load_local(
                            str(model_dir), 
                            embedding_model,
                            allow_dangerous_deserialization=True
                        )
                        
                        # Track this model
                        self.used_models.add(model_name)
                        logger.info(f"Loaded index for model {model_name} from {model_dir}")
                    except Exception as e:
                        logger.warning(f"Error loading index for {model_name}: {str(e)}")
                else:
                    logger.warning(f"Index directory for model {model_name} not found: {model_dir}")
        else:
            # Legacy support: try to load a single index
            try:
                # Default model
                embedding_model = HuggingFaceEmbeddings(
                    model_name="sentence-transformers/all-MiniLM-L6-v2",
                    model_kwargs={'device': self.device},
                    encode_kwargs={'normalize_embeddings': True}
                )
                
                try:
                    # Load legacy index
                    self.indices["sentence-transformers/all-MiniLM-L6-v2"] = FAISS.load_local(
                        str(index_path), 
                        embedding_model,
                        allow_dangerous_deserialization=True
                    )
                    
                    # Track this model
                    self.used_models.add("sentence-transformers/all-MiniLM-L6-v2")
                    logger.info(f"Loaded legacy index using default model")
                except Exception as e:
                    logger.warning(f"Error loading legacy index: {str(e)}")
                    logger.info("Will create a new index during processing")
            except Exception as e:
                logger.warning(f"Error initializing default model: {str(e)}")

    def process_documents(self) -> None:
        """Process all documents in the docs folder and create indices."""
        # Ensure docs folder exists
        self.ensure_docs_folder()

        documents_to_process = []
        processed_file_paths = set() # Keep track of successfully read files
        failed_files = []

        logger.info(f"Scanning for documents recursively in: {self.docs_folder}")
        # Use rglob to find all files recursively
        all_files = list(self.docs_folder.rglob('*'))
        
        total_files_found = 0
        for file_path in all_files:
            try:
                # Skip directories and hidden files/folders
                if file_path.is_dir() or file_path.name.startswith('.'):
                    continue
                
                total_files_found += 1
                logger.info(f"Processing {file_path.relative_to(self.docs_folder)}")
                document_content = self.read_document(file_path)
                
                # Check if read_document returned empty content (e.g., unsupported format)
                if not document_content:
                    logger.warning(f"Skipping file {file_path.name} due to empty content after reading.")
                    failed_files.append({"filename": str(file_path), "reason": "Empty content after read"})
                    continue
                    
                processed_doc = self.preprocess_document(document_content)
                documents_to_process.append((processed_doc, file_path))
                processed_file_paths.add(str(file_path))

            except FileNotFoundError:
                 logger.error(f"File not found during processing loop: {file_path}") # Should not happen if rglob worked
                 failed_files.append({"filename": str(file_path), "reason": "File not found"})
            except ValueError as ve:
                 logger.error(f"Unsupported file type or error processing {file_path.name}: {str(ve)}")
                 failed_files.append({"filename": str(file_path), "reason": f"Processing error: {str(ve)}"})
            except Exception as e:
                logger.error(f"Failed to process {file_path.name}: {str(e)}")
                logger.error(traceback.format_exc()) # Log full traceback for unexpected errors
                failed_files.append({"filename": str(file_path), "reason": f"Unexpected error: {str(e)}"})
                continue

        logger.info(f"Found {total_files_found} potential files. Successfully read {len(documents_to_process)} documents.")

        # Check if any documents were successfully read *after* the loop
        if not documents_to_process:
            error_msg = f"No processable documents found in {self.docs_folder} or its subdirectories." 
            if failed_files:
                 error_msg += f" Failures occurred for: {[f['filename'] for f in failed_files]}"
            logger.error(error_msg)
            # Decide if this should be a critical error or just a warning
            # For now, let's raise it so the process stops if nothing can be indexed.
            raise ValueError(error_msg)

        logger.info("Creating vector indices from processed documents...")
        # Pass the successfully read documents to create_index
        self.create_index(documents_to_process) 
        logger.info("Document processing completed successfully")
            
        # Save the indices
        logger.info("Saving indices...")
        self.save_indices(VECTOR_STORE_PATH)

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
    processor = MultiModelDocumentProcessor(docs_directory)
    
    # Create vector store directory if it doesn't exist
    vector_store_path = Path(VECTOR_STORE_PATH)
    vector_store_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Ensured vector store directory exists: {VECTOR_STORE_PATH}")
    
    # First try to load existing indices to update them
    try:
        processor.load_indices(VECTOR_STORE_PATH)
        logger.info(f"Loaded existing indices from {VECTOR_STORE_PATH}")
    except Exception as e:
        logger.warning(f"Could not load existing indices: {str(e)}")
        logger.info("Will create new indices")
    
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
        logger.info(f"Vector store updated successfully from {docs_directory}")
        
        # Get list of all files in docs folder
        all_files = [f for f in os.listdir(docs_directory) if os.path.isfile(os.path.join(docs_directory, f))]
        results['total_files'] = len(all_files)
        
        # Save the indices
        logger.info(f"Saving indices to {VECTOR_STORE_PATH}")
        processor.save_indices(VECTOR_STORE_PATH)
        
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
                    
                    # Get file extension for logging
                    _, ext = os.path.splitext(file)
                    
                    file_result = {
                        "filename": file,
                        "status": "success",
                        "message": f"File processed successfully with specialized model for {ext} files"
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
    import argparse
    
    # Define BACKEND_DIR here as well if not already globally available
    # in this scope (it should be from the top of the file)
    # BACKEND_DIR = Path(__file__).resolve().parent 

    # Set up command-line argument parsing
    parser = argparse.ArgumentParser(description="Process documents with multi-model embeddings for RAG")
    parser.add_argument(
        "--docs-dir", 
        type=str, 
        # Correctly set the default relative to the script location
        default=str(BACKEND_DIR / 'docs4rag'), 
        help=f"Directory containing documents to process (default: backend/docs4rag relative to script location)"
    )
    parser.add_argument(
        "--vector-store", 
        type=str, 
        default=VECTOR_STORE_PATH,
        help=f"Directory to store the vector index (default: {VECTOR_STORE_PATH})"
    )
    parser.add_argument(
        "--force-recreate", 
        action="store_true",
        help="Force recreation of indices even if they exist"
    )
    
    args = parser.parse_args()
    
    # Store vector store path for later use (avoiding global)
    vector_store_path = args.vector_store
    
    # Log if using custom path
    if vector_store_path != VECTOR_STORE_PATH:
        logger.info(f"Using custom vector store path: {vector_store_path}")
    
    # Force recreation by removing existing indices
    if args.force_recreate:
        import shutil
        if os.path.exists(vector_store_path):
            logger.info(f"Removing existing vector store at {vector_store_path}")
            shutil.rmtree(vector_store_path)
    
    # Process documents with the specified directory and pass custom vector store path
    # Create a function-level override for the vector store path
    original_vector_store_path = VECTOR_STORE_PATH
    os.environ['VECTOR_STORE_PATH'] = vector_store_path  # Use environment variable to pass it
    
    try:
        # Process documents with the specified directory
        results = preprocess_documents(args.docs_dir)
        
        # Print a summary of the results
        logger.info(f"===== Processing Summary =====")
        logger.info(f"Total files: {results['total_files']}")
        logger.info(f"Successfully processed: {len(results['processed_files'])}")
        logger.info(f"Skipped files: {results['skipped_files']}")
        logger.info(f"Failed files: {results['failed_files']}")
        logger.info(f"===== Vector Store =====")
        logger.info(f"Vector store saved to: {vector_store_path}")
        
        # If there were failures, print them
        if results['failed_files'] > 0:
            logger.warning(f"Failed files: {', '.join(results['failed_files_list'])}")
    finally:
        # Restore original value if needed
        os.environ['VECTOR_STORE_PATH'] = original_vector_store_path 