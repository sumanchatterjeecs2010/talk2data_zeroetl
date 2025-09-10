import asyncio
import sys
import os
from pathlib import Path

# Add the project root directory to the Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.services.document_processor import DocumentProcessor
from backend.config.logging_config import rag_logger

async def test_document_processing():
    # Initialize document processor
    doc_processor = DocumentProcessor()
    
    print("\n=== Testing Document Processing ===\n")
    
    # Process and show document contents
    data_dir = Path("data")
    if data_dir.exists():
        print("\nProcessing documents in data directory:")
        print("-" * 50)
        for file_path in data_dir.glob("*"):
            if file_path.is_file():
                print(f"\nProcessing file: {file_path}")
                try:
                    result = doc_processor.process_document(str(file_path))
                    if result.get('error'):
                        print(f"Error processing {file_path}: {result['error']}")
                    else:
                        print("\nDocument Content Preview:")
                        print("-" * 30)
                        # Show first 500 characters of content
                        content_preview = result['content'][:500] + "..." if len(result['content']) > 500 else result['content']
                        print(content_preview)
                        print(f"\nTotal content length: {len(result['content'])} characters")
                except Exception as e:
                    print(f"Error processing {file_path}: {str(e)}")
    else:
        print("\nNo data directory found. Skipping document processing.")

if __name__ == "__main__":
    # Run the test
    asyncio.run(test_document_processing()) 