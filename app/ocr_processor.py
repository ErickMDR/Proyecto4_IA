import pytesseract
from PIL import Image
import PyPDF2
from pdf2image import convert_from_path
import io
import os
import sys

class OCRProcessor:
    def __init__(self):
        pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
    
    def extract_text_from_image(self, image_path):
        """Extrae texto de una imagen usando Tesseract"""
        try:
            # Preprocesamiento de imagen para mejor OCR
            image = Image.open(image_path)
            
            # Convertir a escala de grises si es color
            if image.mode != 'L':
                image = image.convert('L')
            
            # Aumentar contraste
            # image = ImageEnhance.Contrast(image).enhance(2.0)
            
            text = pytesseract.image_to_string(image, lang='spa')
            return text, 0.5
        except Exception as e:
            print(f"Error en OCR de imagen: {e}")
            return "", 0.0
    
    def extract_text_from_pdf(self, pdf_path):
        """Extrae texto de PDF, intenta primero extracción directa y luego OCR si falla"""
        text = ""
        confidence = 0.0
        
        try:
            poppler_path = r'C:\poppler\Library\bin' 
            
            # Intentar extracción directa de texto del PDF
            with open(pdf_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                for page in reader.pages:
                    text += page.extract_text() + "\n"
            
            # Si el texto extraído es muy corto, probablemente sea un PDF escaneado
            if len(text.strip()) < 50:
                images = convert_from_path(pdf_path, dpi=300, poppler_path=poppler_path)
                text = ""
                for image in images:
                    page_text, _ = self.extract_text_from_image_buffer(image)
                    text += page_text + "\n"
                confidence = 0.6
            else:
                confidence = 0.8
                
        except Exception as e:
            print(f"Error procesando PDF: {e}")
            # Fallback a OCR
            try:
                images = convert_from_path(pdf_path, dpi=300, poppler_path=poppler_path)
                text = ""
                for image in images:
                    page_text, _ = self.extract_text_from_image_buffer(image)
                    text += page_text + "\n"
                confidence = 0.6
            except Exception as e2:
                print(f"Error crítico en OCR de PDF: {e2}")
                return "", 0.0
        
        return text, confidence
    
    def extract_text_from_image_buffer(self, image):
        """Extrae texto de un buffer de imagen"""
        try:
            text = pytesseract.image_to_string(image, lang='spa')
            return text, 0.5
        except Exception as e:
            print(f"Error en OCR de buffer: {e}")
            return "", 0.0
    
    def process_file(self, file_path):
        """Procesa cualquier tipo de archivo y extrae texto"""
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext in ['.jpg', '.jpeg', '.png', '.tiff', '.bmp']:
            return self.extract_text_from_image(file_path)
        elif file_ext == '.pdf':
            return self.extract_text_from_pdf(file_path)
        else:
            raise ValueError(f"Formato de archivo no soportado: {file_ext}")