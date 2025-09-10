import os
import mimetypes
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from PyPDF2 import PdfReader
import pandas as pd
from typing import Dict, Any
from config.logging_config import rag_logger

class DocumentProcessor:
    def __init__(self):
        # Initialize mimetypes
        mimetypes.init()

    def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        Process a document based on its file type and extract text content.
        
        Args:
            file_path: Path to the document
            
        Returns:
            Dictionary containing the extracted text and metadata
        """
        try:
            mime_type, _ = mimetypes.guess_type(file_path)
            rag_logger.info(f"Processing document: {file_path} (MIME type: {mime_type})")
            
            if mime_type == 'application/pdf':
                return self._process_pdf(file_path)
            elif mime_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document':
                return self._process_docx(file_path)
            elif mime_type == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet':
                return self._process_excel(file_path)
            elif mime_type == 'application/vnd.openxmlformats-officedocument.presentationml.presentation':
                return self._process_pptx(file_path)
            elif mime_type == 'text/plain':
                return self._process_txt(file_path)
            elif mime_type == 'text/csv':
                return self._process_csv(file_path)
            else:
                rag_logger.warning(f"Unsupported file type: {mime_type} for {file_path}")
                return {'content': '', 'source': file_path, 'error': f'Unsupported file type: {mime_type}'}
                
        except Exception as e:
            rag_logger.error(f"Error processing document {file_path}: {str(e)}")
            return {'content': '', 'source': file_path, 'error': str(e)}

    def _process_pdf(self, file_path: str) -> Dict[str, Any]:
        """Process PDF files"""
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return {'content': text, 'source': file_path}

    def _process_docx(self, file_path: str) -> Dict[str, Any]:
        """Process Word documents"""
        doc = Document(file_path)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return {'content': text, 'source': file_path}

    def _process_excel(self, file_path: str) -> Dict[str, Any]:
        """Process Excel files"""
        wb = load_workbook(file_path, data_only=True)
        text = ""
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            text += f"Sheet: {sheet}\n"
            for row in ws.rows:
                text += "\t".join([str(cell.value) if cell.value else "" for cell in row]) + "\n"
        return {'content': text, 'source': file_path}

    def _process_pptx(self, file_path: str) -> Dict[str, Any]:
        """Process PowerPoint files"""
        prs = Presentation(file_path)
        text = ""
        for slide in prs.slides:
            text += f"Slide {slide.slide_number}\n"
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    text += shape.text + "\n"
        return {'content': text, 'source': file_path}

    def _process_txt(self, file_path: str) -> Dict[str, Any]:
        """Process text files"""
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        return {'content': text, 'source': file_path}

    def _process_csv(self, file_path: str) -> Dict[str, Any]:
        """Process CSV files"""
        df = pd.read_csv(file_path)
        text = df.to_string()
        return {'content': text, 'source': file_path} 