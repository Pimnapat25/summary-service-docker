import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from backend.services.summary_generator import SummaryGenerator

@pytest.fixture
def generator():
    return SummaryGenerator()

@pytest.fixture
def sample_analysis():
    return {
        "word_count": 500,
        "primary_type": "general",
        "has_math": False,
        "has_code": False,
        "language": "english",
        "complexity_score": 0.6
    }

def test_language_detection(generator):
    """Test language detection"""
    english_text = "This is English text about research"
    thai_text = "นี่คือข้อความภาษาไทยเกี่ยวกับการวิจัย"
    
    assert generator.detect_language(english_text) == "english"
    assert generator.detect_language(thai_text) == "thai"

@pytest.mark.asyncio
async def test_generate_summary_english(generator, sample_analysis):
    """Test English summary generation with vLLM"""
    text = "This is a research paper about machine learning."
    
    with patch('httpx.AsyncClient') as mock_client:
        # Mock successful vLLM response
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "text": """## Summary
This research explores machine learning applications.

## Key Points
- Machine learning algorithms
- Research methodology
- Performance evaluation

## Methodology
Experimental approach was used.

## Contributions
Novel insights into ML applications."""
                }
            ]
        }
        
        mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
        
        result = await generator.generate_summary(text, sample_analysis)
        
        assert "summary" in result
        assert "key_points" in result
        assert result["language_detected"] == "english"
        assert "error" not in result

@pytest.mark.asyncio
async def test_generate_summary_thai(generator):
    """Test Thai summary generation with Pathumma"""
    text = "นี่คืองานวิจัยเกี่ยวกับปัญญาประดิษฐ์และการเรียนรู้ของเครื่อง"
    analysis = {"word_count": 100, "primary_type": "general", "language": "thai"}
    
    with patch('aift.setting.set_api_key'), \
         patch('aift.multimodal.textqa.chat') as mock_chat:
        
        mock_chat.side_effect = [
            "สรุปการวิจัย: งานนี้ศึกษาเกี่ยวกับ AI และ ML",
            "ประเด็นสำคัญ:\n1. ปัญญาประดิษฐ์\n2. การเรียนรู้\n3. อัลกอริทึม"
        ]
        
        result = await generator.generate_summary(text, analysis)
        
        assert "summary" in result
        assert result["language_detected"] == "thai"
        assert result["llm_used"] == "Pathumma LLM"

@pytest.mark.asyncio
async def test_error_handling(generator, sample_analysis):
    """Test error handling in summary generation"""
    text = "Test text"
    
    with patch('httpx.AsyncClient') as mock_client:
        # Mock API error
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        
        mock_client.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
        
        result = await generator.generate_summary(text, sample_analysis)
        
        assert "error" in result

def test_response_parsing(generator):
    """Test parsing of structured LLM responses"""
    response_text = """## Summary
This is a test summary of the research paper.

## Key Points
- First key point
- Second key point
- Third key point

## Methodology
Experimental methodology was used.

## Contributions
Novel contributions to the field."""
    
    result = generator._parse_summary_response(response_text, "test_model")
    
    assert result["summary"] == "This is a test summary of the research paper."
    assert len(result["key_points"]) == 3
    assert "First key point" in result["key_points"]
    assert result["methodology"] == "Experimental methodology was used."
    assert result["contributions"] == "Novel contributions to the field."
