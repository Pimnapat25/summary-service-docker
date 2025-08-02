import pytest
from io import BytesIO
from backend.services.pdf_processor import PDFProcessor
import PyPDF2

@pytest.fixture
def processor():
    return PDFProcessor()

@pytest.fixture
def sample_pdf_bytes():
    """Create a simple PDF for testing"""
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter
    
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=letter)
    p.drawString(100, 750, "This is a test PDF document.")
    p.drawString(100, 730, "It contains sample text for testing PDF processing.")
    p.drawString(100, 710, "The system should extract this text successfully.")
    p.showPage()
    p.save()
    
    buffer.seek(0)
    return buffer.getvalue()

def test_pdf_validation_success(processor, sample_pdf_bytes):
    """Test successful PDF validation"""
    result = processor.validate_pdf(sample_pdf_bytes)
    
    assert result["valid"] == True
    assert result["page_count"] > 0
    assert result["has_text"] == True

def test_pdf_validation_invalid_data(processor):
    """Test PDF validation with invalid data"""
    invalid_data = b"This is not a PDF file"
    result = processor.validate_pdf(invalid_data)
    
    assert result["valid"] == False
    assert "error" in result

def test_text_extraction(processor, sample_pdf_bytes):
    """Test text extraction from PDF"""
    result = processor.extract_text_from_pdf(sample_pdf_bytes)
    
    assert result["extraction_success"] == True
    assert len(result["text"]) > 0
    assert "test PDF document" in result["text"]
    assert result["word_count"] > 0
    assert result["page_count"] > 0

def test_metadata_extraction(processor, sample_pdf_bytes):
    """Test metadata extraction"""
    result = processor.extract_text_from_pdf(sample_pdf_bytes)
    
    assert "metadata" in result
    assert result["metadata"]["page_count"] > 0

def test_quality_assessment(processor):
    """Test extraction quality assessment"""
    good_text = "This is a well-structured research paper with proper sentences and formatting."
    poor_text = "Th!s @s p##r t3xt w!th m@ny sp3c!@l ch@rs"
    
    good_score = processor._assess_extraction_quality(good_text)
    poor_score = processor._assess_extraction_quality(poor_text)
    
    assert good_score > poor_score
    assert 0 <= good_score <= 1
    assert 0 <= poor_score <= 1

def test_text_cleaning(processor):
    """Test text cleaning functionality"""
    messy_text = "This   is    messy\n\n\n\ntext   with   extra\r\n\r\nwhitespace."
    cleaned = processor._clean_extracted_text(messy_text)
    
    assert "    " not in cleaned  # Multiple spaces should be reduced
    assert "\n\n\n" not in cleaned  # Excessive newlines should be reduced

def test_empty_pdf_handling(processor):
    """Test handling of empty/corrupted PDF"""
    empty_bytes = b""
    result = processor.extract_text_from_pdf(empty_bytes)
    
    assert result["extraction_success"] == False
    assert "error" in result
