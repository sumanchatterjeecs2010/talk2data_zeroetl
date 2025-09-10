"""
Single document processor for the RAG system.
Handles processing and indexing of individual documents into the vector store.
"""

import os
import logging
import torch
from pathlib import Path
from typing import Union
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_community.document_loaders import (
    TextLoader,
    UnstructuredPDFLoader,
    CSVLoader,
    UnstructuredExcelLoader,
    UnstructuredWordDocumentLoader,
    PDFPlumberLoader,
    PyPDFLoader,
    BSHTMLLoader,
    UnstructuredMarkdownLoader
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def get_document_loader(file_path: str):
    """Get the appropriate document loader based on file extension"""
    file_extension = os.path.splitext(file_path)[1].lower()
    
    if file_extension == '.pdf':
        try:
            # Try PDFPlumberLoader first
            return PDFPlumberLoader(file_path)
        except Exception as e:
            logger.warning(f"PDFPlumberLoader failed: {str(e)}, trying PyPDFLoader")
            try:
                # Try PyPDFLoader as fallback
                return PyPDFLoader(file_path)
            except Exception as e:
                logger.warning(f"PyPDFLoader failed: {str(e)}, trying UnstructuredPDFLoader")
                # Use UnstructuredPDFLoader as final fallback
                return UnstructuredPDFLoader(file_path)
    elif file_extension == '.txt':
        return TextLoader(file_path)
    elif file_extension == '.csv':
        return CSVLoader(file_path)
    elif file_extension in ['.xlsx', '.xls']:
        return UnstructuredExcelLoader(file_path)
    elif file_extension in ['.docx', '.doc']:
        # Note: .doc might still have issues depending on unstructured's capabilities
        return UnstructuredWordDocumentLoader(file_path)
    elif file_extension == '.html':
        return BSHTMLLoader(file_path)
    elif file_extension == '.md':
        return UnstructuredMarkdownLoader(file_path)
    else:
        raise ValueError(f"Unsupported file type: {file_extension}. Supported types: .pdf, .txt, .csv, .xlsx, .xls, .docx, .doc, .html, .md")

def process_single_document(file_path: Union[str, Path], vector_store_path: str = "vector_store") -> bool:
    """
    Process a single document and update the vector store.
    
    Args:
        file_path (Union[str, Path]): Path to the document to process
        vector_store_path (str): Path to the vector store directory
        
    Returns:
        bool: True if processing was successful, False otherwise
    """
    try:
        # Convert string path to Path object if needed
        if isinstance(file_path, str):
            file_path = Path(file_path)
            
        logger.info(f"Processing document: {file_path.name}")
        
        # Get the appropriate document loader
        loader = get_document_loader(str(file_path))
        
        # Load and process the document
        try:
            docs = loader.load()
            if not docs:
                logger.warning(f"No content extracted from {file_path}")
                return False
            logger.info(f"Successfully loaded document: {file_path.name}")
            
            # Ensure each document has the source metadata
            for doc in (docs if isinstance(docs, list) else [docs]):
                if 'source' not in doc.metadata:
                    doc.metadata['source'] = str(file_path)
                
        except Exception as e:
            logger.error(f"Error loading document: {str(e)}")
            return False
        
        # Initialize text splitter
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        try:
            # Handle both single documents and lists of documents
            if isinstance(docs, list):
                chunks = text_splitter.split_documents(docs)
            else:
                chunks = text_splitter.split_documents([docs])
            
            # Ensure each chunk has the source metadata
            for chunk in chunks:
                if 'source' not in chunk.metadata:
                    chunk.metadata['source'] = str(file_path)
            
            if not chunks:
                logger.warning(f"No text chunks created from {file_path}")
                return False
                
            chunk_count = len(chunks)
            logger.info(f"Created {chunk_count} chunks from document")
            
        except Exception as e:
            logger.error(f"Error splitting document into chunks: {str(e)}")
            return False
            
        # Initialize embeddings with GPU support if available
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': device},
            encode_kwargs={'normalize_embeddings': True, 'batch_size': 32}
        )
        
        # Process chunks in batches
        try:
            if os.path.exists(vector_store_path):
                logger.info("Loading existing vector store...")
                vector_store = FAISS.load_local(vector_store_path, embeddings)
                
                # Add new chunks in batches
                batch_size = 32
                for i in range(0, len(chunks), batch_size):
                    batch = chunks[i:i + batch_size]
                    vector_store.add_documents(batch)
                    progress = min(100, ((i + len(batch)) / len(chunks)) * 100)
                    logger.info(f"Processing progress: {progress:.1f}%")
            else:
                logger.info("Creating new vector store...")
                vector_store = FAISS.from_documents(chunks, embeddings)
            
            # Save the updated vector store
            vector_store.save_local(vector_store_path)
            logger.info(f"Successfully processed and indexed {file_path.name}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating vector store: {str(e)}")
            return False
            
    except Exception as e:
        logger.error(f"Error processing document {file_path}: {str(e)}")
        return False

if __name__ == "__main__":
    # Example usage
    import sys
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
        success = process_single_document(file_path)
        if success:
            print(f"✓ Successfully processed {file_path}")
        else:
            print(f"✗ Failed to process {file_path}")
    else:
        print("Please provide a file path as an argument") 