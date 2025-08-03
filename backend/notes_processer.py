# notes_processor.py

import os
import io
import logging
from pypdf import PdfReader
from docx import Document
from pptx import Presentation
import pytesseract
import cv2
import tempfile
import mimetypes
from PIL import Image
import csv
import numpy as np # Added for PIL to OpenCV conversion

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Ensure pytesseract finds the executable (Windows)
try:
    pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
except:
    # Try alternative paths or let it use system default
    pass

def extract_text_from_pdf(content):
    """Extract text from PDF content."""
    try:
        reader = PdfReader(io.BytesIO(content))
        text = ""
        for page in reader.pages:
            try:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
            except Exception as e:
                logger.warning(f"Failed to extract text from PDF page: {e}")
                continue
        return text.strip()
    except Exception as e:
        logger.error(f"Failed to process PDF file: {e}")
        return ""

def extract_text_from_docx(content):
    """Extract text from DOCX content."""
    try:
        doc = Document(io.BytesIO(content))
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)
        return "\n".join(paragraphs)
    except Exception as e:
        logger.error(f"Failed to process DOCX file: {e}")
        return ""

def extract_text_from_pptx(content):
    """Extract text from PPTX content."""
    try:
        prs = Presentation(io.BytesIO(content))
        text_runs = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    text_runs.append(shape.text)
        return "\n".join(text_runs)
    except Exception as e:
        logger.error(f"Failed to process PPTX file: {e}")
        return ""

def extract_text_from_image(content):
    """Extract text from image using OCR."""
    try:
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        
        try:
            # Read image with OpenCV
            img = cv2.imread(tmp_path)
            if img is None:
                # Try with PIL if OpenCV fails
                pil_img = Image.open(tmp_path)
                img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
            
            # Extract text using OCR
            text = pytesseract.image_to_string(img)
            return text.strip()
        finally:
            # Clean up temporary file
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    except Exception as e:
        logger.error(f"Failed to process image file: {e}")
        return ""

def extract_text_from_csv(content):
    """Extract text from CSV content."""
    try:
        text_content = content.decode('utf-8')
        csv_reader = csv.reader(io.StringIO(text_content))
        rows = []
        for row in csv_reader:
            if any(cell.strip() for cell in row):  # Skip empty rows
                rows.append(" | ".join(cell.strip() for cell in row))
        return "\n".join(rows)
    except Exception as e:
        logger.error(f"Failed to process CSV file: {e}")
        return ""

def extract_text_from_rtf(content):
    """Extract text from RTF content (basic implementation)."""
    try:
        text_content = content.decode('utf-8', errors='ignore')
        # Simple RTF text extraction - remove RTF markup
        import re
        # Remove RTF control words and braces
        text = re.sub(r'\\[a-z]+\d*\s?', '', text_content)
        text = re.sub(r'[{}]', '', text)
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        return text.strip()
    except Exception as e:
        logger.error(f"Failed to process RTF file: {e}")
        return ""

def detect_file_type(filename, content):
    """Detect file type using both extension and content analysis."""
    # First try MIME type detection
    mime_type, _ = mimetypes.guess_type(filename)
    
    # Extension-based detection
    ext = os.path.splitext(filename)[1].lower()
    
    # Content-based detection for images
    if mime_type and mime_type.startswith('image/'):
        return 'image'
    
    # Extension-based mapping
    file_type_map = {
        '.txt': 'text',
        '.pdf': 'pdf',
        '.docx': 'docx',
        '.doc': 'docx',  # Try to handle .doc as .docx
        '.pptx': 'pptx',
        '.ppt': 'pptx',  # Try to handle .ppt as .pptx
        '.csv': 'csv',
        '.rtf': 'rtf',
        '.png': 'image',
        '.jpg': 'image',
        '.jpeg': 'image',
        '.gif': 'image',
        '.bmp': 'image',
        '.tiff': 'image',
        '.tif': 'image'
    }
    
    return file_type_map.get(ext, 'unknown')

def process_uploaded_files(filename, content):
    """
    Detects file type and extracts text accordingly with comprehensive error handling.
    """
    try:
        file_type = detect_file_type(filename, content)
        logger.info(f"Processing file: {filename} (detected type: {file_type})")
        
        if file_type == 'text':
            return content.decode("utf-8", errors='ignore')
        elif file_type == 'pdf':
            return extract_text_from_pdf(content)
        elif file_type == 'docx':
            return extract_text_from_docx(content)
        elif file_type == 'pptx':
            return extract_text_from_pptx(content)
        elif file_type == 'image':
            return extract_text_from_image(content)
        elif file_type == 'csv':
            return extract_text_from_csv(content)
        elif file_type == 'rtf':
            return extract_text_from_rtf(content)
        else:
            logger.warning(f"Unsupported file type for {filename}")
            return f"Unsupported file type: {filename}"
            
    except Exception as e:
        logger.error(f"Error processing file {filename}: {e}")
        return f"Error processing file {filename}: {str(e)}"
