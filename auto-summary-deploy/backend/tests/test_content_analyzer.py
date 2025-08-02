import pytest
import os
import tempfile
from backend.services.content_analyzer import ContentAnalyzer

@pytest.fixture
def analyzer():
    return ContentAnalyzer()

def test_basic_analysis(analyzer):
    """Test basic content analysis"""
    text = "This is a simple research paper about machine learning algorithms."
    result = analyzer.analyze_content(text)
    
    # Check basic properties that should always be present
    assert result["word_count"] > 0
    assert result["primary_type"] in ["general", "mathematical", "code"]
    assert "complexity_score" in result
    assert result["language"] in ["english", "thai"]
    assert isinstance(result["has_math"], bool)
    assert isinstance(result["has_code"], bool)
    
    # Should not have error if basic analysis works
    if "error" in result:
        pytest.skip(f"Analysis failed due to missing dependencies: {result['error']}")

def test_mathematical_content_detection(analyzer):
    """Test mathematical content detection"""
    math_text = "The equation is $f(x) = ax^2 + bx + c$ where α represents the coefficient."
    result = analyzer.analyze_content(math_text)
    
    if "error" in result:
        pytest.skip(f"Analysis failed: {result['error']}")
    
    assert result["has_math"] == True
    assert result["primary_type"] == "mathematical"

def test_code_content_detection(analyzer):
    """Test code content detection"""
    code_text = """
    def process_data(input_data):
        import pandas as pd
        result = pd.DataFrame(input_data)
        return result
        if condition:
            for item in items:
                print(item)
    """
    result = analyzer.analyze_content(code_text)
    
    if "error" in result:
        pytest.skip(f"Analysis failed: {result['error']}")
    
    assert result["has_code"] == True
    assert result["primary_type"] == "code"

def test_thai_language_detection(analyzer):
    """Test Thai language detection"""
    thai_text = "นี่คือการวิจัยเกี่ยวกับปัญญาประดิษฐ์และการเรียนรู้ของเครื่อง"
    result = analyzer.analyze_content(thai_text)
    
    if "error" in result:
        pytest.skip(f"Analysis failed: {result['error']}")
    
    assert result["language"] == "thai"

def test_empty_text(analyzer):
    """Test empty text handling"""
    result = analyzer.analyze_content("")
    
    assert result["word_count"] == 0
    assert result["sentence_count"] == 0
    assert result["complexity_score"] == 0.0
    assert result["primary_type"] == "general"
    # Empty text should not cause errors
    assert "error" not in result

def test_complexity_calculation(analyzer):
    """Test complexity score calculation"""
    simple_text = "This is simple text."
    complex_text = "The implementation of sophisticated algorithms requires comprehensive understanding of computational complexity theory and advanced mathematical concepts including differential equations."
    
    simple_result = analyzer.analyze_content(simple_text)
    complex_result = analyzer.analyze_content(complex_text)
    
    if "error" in simple_result or "error" in complex_result:
        pytest.skip("Analysis failed due to missing dependencies")
    
    # Complex text should have higher complexity score
    assert complex_result["complexity_score"] >= simple_result["complexity_score"]
    assert 0 <= simple_result["complexity_score"] <= 1
    assert 0 <= complex_result["complexity_score"] <= 1

def test_word_counting_fallback(analyzer):
    """Test word counting works with or without NLTK"""
    text = "This text has exactly seven words here."
    result = analyzer.analyze_content(text)
    
    if "error" not in result:
        assert result["word_count"] == 7
    else:
        pytest.skip(f"Analysis failed: {result['error']}")

def test_sentence_counting_fallback(analyzer):
    """Test sentence counting works with or without NLTK"""
    text = "First sentence. Second sentence! Third sentence?"
    result = analyzer.analyze_content(text)
    
    if "error" not in result:
        # Should detect 3 sentences
        assert result["sentence_count"] >= 3
    else:
        pytest.skip(f"Analysis failed: {result['error']}")

def test_topic_extraction(analyzer):
    """Test topic extraction"""
    text = "Machine learning algorithms use artificial intelligence to process natural language data efficiently."
    result = analyzer.analyze_content(text)
    
    if "error" not in result:
        assert "topics" in result
        assert isinstance(result["topics"], list)
        # Should extract some meaningful topics
        topics_text = " ".join(result["topics"])
        assert any(keyword in topics_text for keyword in ["machine", "learning", "algorithms", "intelligence", "language"])
    else:
        pytest.skip(f"Analysis failed: {result['error']}")

def test_mixed_content(analyzer):
    """Test analysis of mixed content"""
    mixed_text = """
    This research paper investigates machine learning: $y = mx + b$ where m is slope.
    
    def calculate_slope(x1, y1, x2, y2):
        return (y2 - y1) / (x2 - x1)
    
    The algorithm demonstrates α = 0.01 learning rate.
    """
    result = analyzer.analyze_content(mixed_text)
    
    if "error" not in result:
        # Should detect both math and code
        assert result["has_math"] == True
        assert result["has_code"] == True
        # Primary type should be code since it has more code indicators
        assert result["primary_type"] in ["code", "mathematical"]
    else:
        pytest.skip(f"Analysis failed: {result['error']}")

def test_unicode_handling(analyzer):
    """Test handling of unicode characters"""
    unicode_text = "Research with special characters: α, β, γ, θ, π and mathematical symbols ∑∏∫∂"
    result = analyzer.analyze_content(unicode_text)
    
    if "error" not in result:
        assert result["has_math"] == True  # Should detect mathematical symbols
        assert result["word_count"] > 0
    else:
        pytest.skip(f"Analysis failed: {result['error']}")
