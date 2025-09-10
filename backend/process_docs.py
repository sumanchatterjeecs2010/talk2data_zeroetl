import sys
import os
from pathlib import Path

# Add the project root directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.document_processor import DocumentProcessor
from backend.config.logging_config import rag_logger

def process_documents():
    # Initialize document processor
    doc_processor = DocumentProcessor()
    
    # Path to docs4rag folder in backend directory
    docs_dir = Path(__file__).parent / "docs4rag"
    
    if not docs_dir.exists():
        print(f"Error: {docs_dir} directory not found!")
        return
    
    # Combined text from all documents
    combined_text = ""
    
    print("\n=== Processing Documents from docs4rag ===\n")
    
    # Process each document in the directory
    for file_path in docs_dir.glob("*"):
        if file_path.is_file():
            print(f"\nProcessing: {file_path}")
            try:
                result = doc_processor.process_document(str(file_path))
                if result.get('error'):
                    print(f"Error processing {file_path}: {result['error']}")
                else:
                    # Add document content to combined text
                    combined_text += f"\n\n=== Content from {file_path.name} ===\n"
                    combined_text += result['content']
                    combined_text += "\n" + "="*50 + "\n"
            except Exception as e:
                print(f"Error processing {file_path}: {str(e)}")
    
    # Print the combined text
    print("\n=== Combined Document Contents ===\n")
    print(combined_text)
    print(f"\nTotal combined text length: {len(combined_text)} characters")

if __name__ == "__main__":
    process_documents() 