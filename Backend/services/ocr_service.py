import os
import uuid
import csv
from pathlib import Path
from typing import List, Dict
import pytesseract
from pytesseract import Output
from pdf2image import convert_from_path
from PIL import Image, ImageEnhance, ImageFilter
import platform
from tempfile import TemporaryDirectory
import cv2
import numpy as np
import PyPDF2
from config import get_settings

settings = get_settings()

class OCRService:
    """Service for handling OCR operations on PDF files"""
    
    def __init__(self):
        # Set tesseract path for Windows
        if platform.system() == "Windows":
            pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
            self.poppler_path = settings.poppler_path
        else:
            self.poppler_path = None
    
    def check_if_pdf_has_text(self, pdf_path: str) -> bool:
        """
        Check if PDF already contains extractable text
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            True if PDF has text, False otherwise
        """
        try:
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages[:3]:  # Check first 3 pages
                    text = page.extract_text()
                    if text and len(text.strip()) > 50:  # Has meaningful text
                        return True
            return False
        except Exception:
            return False
    
    def extract_words_from_pdf(self, pdf_path: str) -> List[Dict[str, any]]:
        """
        Extract text directly from PDF with word positions (if available)
        Note: PyPDF2 doesn't provide bounding boxes, so we use simple word extraction
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            List of dictionaries with word-level data
        """
        results = []
        word_id = 0
        
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page_num, page in enumerate(pdf_reader.pages, start=1):
                text = page.extract_text()
                words = text.split()
                
                # Get PDF page dimensions (in points, 72 DPI)
                mediabox = page.mediabox
                page_width = float(mediabox.width)
                page_height = float(mediabox.height)
                
                for word in words:
                    word_id += 1
                    results.append({
                        "word_id": word_id,
                        "page_number": page_num,
                        "word": word.strip(),
                        "left": None,
                        "top": None,
                        "width": None,
                        "height": None,
                        "confidence": 100,
                        "page_width": page_width,
                        "page_height": page_height
                    })
                print("printing the word data: ", results)
        
        return results

    
    def preprocess_image(self, image: Image.Image) -> Image.Image:
        """
        Preprocess image to improve OCR accuracy
        
        Args:
            image: PIL Image object
            
        Returns:
            Preprocessed PIL Image
        """
        # Convert PIL to OpenCV format
        img_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
        
        # Convert to grayscale
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        
        # Apply bilateral filter to reduce noise while keeping edges sharp
        denoised = cv2.bilateralFilter(gray, 9, 75, 75)
        
        # Increase contrast
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(denoised)
        
        # Apply adaptive thresholding
        binary = cv2.adaptiveThreshold(
            enhanced, 
            255, 
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 
            11, 
            2
        )
        
        # Convert back to PIL Image
        return Image.fromarray(binary)
    
    def pdf_to_word_data(self, pdf_path: str) -> List[Dict[str, any]]:
        """Convert PDF pages to word-level data with bounding boxes"""
        
        if self.check_if_pdf_has_text(pdf_path):
            print("PDF has extractable text, extracting directly (no bbox available)...")
            return self.extract_words_from_pdf(pdf_path)
        
        print("PDF is scanned image, performing OCR with bounding boxes...")
        
        pdf_file = Path(pdf_path)
        all_words = []
        word_id = 0
        
        custom_config = r'--oem 1 --psm 6 -l eng'
        
        with TemporaryDirectory() as tempdir:
            if self.poppler_path:
                pdf_pages = convert_from_path(
                    pdf_file, 
                    dpi=300,  # Standard DPI
                    poppler_path=self.poppler_path
                )
            else:
                pdf_pages = convert_from_path(pdf_file, dpi=300)
            
            for page_num, page in enumerate(pdf_pages, start=1):
                print(f"Processing page {page_num}...")
                
                # Store original image dimensions
                img_width, img_height = page.size
                
                preprocessed = self.preprocess_image(page)
                img_cv = cv2.cvtColor(np.array(preprocessed), cv2.COLOR_GRAY2BGR)
                
                data = pytesseract.image_to_data(
                    img_cv, 
                    config=custom_config,
                    output_type=Output.DICT
                )
                
                n_boxes = len(data['text'])
                for i in range(n_boxes):
                    conf = int(data['conf'][i])
                    text = data['text'][i].strip()
                    
                    if text and conf > 30:
                        word_id += 1
                        all_words.append({
                            "word_id": word_id,
                            "page_number": page_num,
                            "word": text,
                            "left": data['left'][i],
                            "top": data['top'][i],
                            "width": data['width'][i],
                            "height": data['height'][i],
                            "confidence": conf,
                            "page_width": img_width,  # Add this
                            "page_height": img_height  # Add this
                        })
                        print(f"Page {page_num}: image size = {img_width}x{img_height}")
                print('Sample OCR output (first 3 words):')
                print(all_words[:3])
                
                # print(f"Extracted {len([w for w in all_words if w['page_number'] == page_num])} words from page {page_num}")
        
        return all_words

    
    async def process_pdf_and_save_ocr(self, case_id: uuid.UUID, pdf_path: str) -> str:
        """
        Process PDF with OCR and save word-level results to CSV
        
        Args:
            case_id: UUID of the case
            pdf_path: Absolute path to the PDF file
            
        Returns:
            Absolute path to the saved CSV file
        """
        # Perform OCR and get word-level data
        word_data = self.pdf_to_word_data(pdf_path)
        
        # Prepare CSV file path
        case_folder = Path(settings.media_root) / str(case_id)
        csv_path = case_folder / "ocr.csv"
        
        # Save to CSV with word-level data INCLUDING page dimensions
        with open(csv_path, "w", newline="", encoding="utf-8") as csvfile:
            fieldnames = [
                "word_id", 
                "page_number", 
                "word", 
                "left", 
                "top", 
                "width", 
                "height", 
                "confidence",
                "page_width",    # Add this
                "page_height"    # Add this
            ]
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            writer.writeheader()
            for word_info in word_data:
                writer.writerow(word_info)
        
        print(f"✅ OCR complete. Extracted {len(word_data)} words. Saved to {csv_path}")
        
        # Return absolute path as string
        return str(csv_path.absolute())

