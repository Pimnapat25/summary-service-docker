import logging
import PyPDF2
import io
from typing import Dict, Any, Optional
import re

class PDFProcessor:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def extract_text_from_pdf(self, pdf_file_data: bytes) -> Dict[str, Any]:
        """Extract text from PDF file data"""
        try:
            # Create PDF reader from bytes
            pdf_stream = io.BytesIO(pdf_file_data)
            pdf_reader = PyPDF2.PdfReader(pdf_stream)
            
            # Extract metadata
            metadata = self._extract_metadata(pdf_reader)
            
            # Extract text from all pages
            extracted_text = ""
            page_count = len(pdf_reader.pages)
            
            self.logger.info(f"Processing PDF with {page_count} pages")
            
            for page_num, page in enumerate(pdf_reader.pages, 1):
                try:
                    page_text = page.extract_text()
                    extracted_text += f"\n\n--- Page {page_num} ---\n\n{page_text}"
                except Exception as e:
                    self.logger.warning(f"Failed to extract text from page {page_num}: {str(e)}")
                    continue
            
            # Clean and process text
            cleaned_text = self._clean_extracted_text(extracted_text)
            
            result = {
                "text": cleaned_text,
                "metadata": metadata,
                "page_count": page_count,
                "word_count": len(cleaned_text.split()),
                "extraction_success": True,
                "processing_notes": []
            }
            
            # Add quality assessment
            result["quality_score"] = self._assess_extraction_quality(cleaned_text)
            
            self.logger.info(f"PDF processed successfully: {result['word_count']} words extracted")
            return result
            
        except Exception as e:
            self.logger.error(f"PDF processing error: {str(e)}")
            return {
                "error": f"PDF processing failed: {str(e)}",
                "text": "",
                "extraction_success": False,
                "metadata": {},
                "page_count": 0,
                "word_count": 0
            }

    def _extract_metadata(self, pdf_reader: PyPDF2.PdfReader) -> Dict[str, Any]:
        """Extract PDF metadata"""
        try:
            metadata = {}
            
            if pdf_reader.metadata:
                for key, value in pdf_reader.metadata.items():
                    clean_key = key.replace('/', '').lower()
                    metadata[clean_key] = str(value) if value else ""
            
            # Add additional metadata
            metadata["page_count"] = len(pdf_reader.pages)
            
            return metadata
            
        except Exception as e:
            self.logger.warning(f"Metadata extraction failed: {str(e)}")
            return {}

    def _clean_extracted_text(self, text: str) -> str:
        """Clean and normalize extracted text"""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = re.sub(r'\s+', ' ', text)
        
        # Remove page break markers we added
        text = re.sub(r'\n\n--- Page \d+ ---\n\n', '\n\n', text)
        
        # Remove common PDF artifacts
        text = re.sub(r'[^\w\s\n\r\t.,!?;:()\[\]{}"\'`~@#$%^&*+=|\\/<>-]', '', text)
        
        # Normalize line breaks
        text = re.sub(r'\r\n', '\n', text)
        text = re.sub(r'\r', '\n', text)
        
        # Remove excessive newlines
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        return text.strip()

    def _assess_extraction_quality(self, text: str) -> float:
        """Assess quality of extracted text (0.0 - 1.0)"""
        if not text:
            return 0.0
        
        factors = []
        
        # Word count factor
        word_count = len(text.split())
        if word_count > 1000:
            factors.append(1.0)
        elif word_count > 500:
            factors.append(0.8)
        elif word_count > 100:
            factors.append(0.6)
        else:
                        factors.append(0.4)
        
        # Character diversity factor
        unique_chars = len(set(text.lower()))
        char_diversity = min(unique_chars / 50, 1.0)  # Normalize to 0-1
        factors.append(char_diversity)
        
        # Sentence structure factor
        sentences = text.count('.') + text.count('!') + text.count('?')
        sentence_ratio = min(sentences / (word_count / 15), 1.0)  # ~15 words per sentence
        factors.append(sentence_ratio)
        
        # Special character ratio (should be low for good extraction)
        special_chars = len([c for c in text if not c.isalnum() and c not in ' \n\t.,!?;:()[]{}"\'-'])
        special_ratio = special_chars / len(text) if text else 0
        clean_factor = max(0, 1 - special_ratio * 10)  # Penalize excessive special chars
        factors.append(clean_factor)
        
        # Return average of all factors
        return round(sum(factors) / len(factors), 2)

    def validate_pdf(self, pdf_file_data: bytes) -> Dict[str, Any]:
        """Validate PDF file before processing"""
        try:
            pdf_stream = io.BytesIO(pdf_file_data)
            pdf_reader = PyPDF2.PdfReader(pdf_stream)
            
            # Basic validation
            page_count = len(pdf_reader.pages)
            
            if page_count == 0:
                return {"valid": False, "error": "PDF has no pages"}
            
            if page_count > 500:  # Reasonable limit
                return {"valid": False, "error": f"PDF too large: {page_count} pages"}
            
            # Try to extract text from first page
            try:
                first_page_text = pdf_reader.pages[0].extract_text()
                if not first_page_text.strip():
                    return {"valid": False, "error": "Unable to extract text from PDF"}
            except Exception:
                return {"valid": False, "error": "PDF text extraction failed"}
            
            return {
                "valid": True,
                "page_count": page_count,
                "file_size": len(pdf_file_data),
                "has_text": bool(first_page_text.strip())
            }
            
        except Exception as e:
            return {"valid": False, "error": f"PDF validation failed: {str(e)}"}

