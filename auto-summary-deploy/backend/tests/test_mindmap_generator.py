import pytest
from backend.services.mindmap_generator import MindmapGenerator

@pytest.fixture
def generator():
    return MindmapGenerator()

@pytest.fixture
def sample_summary_data():
    return {
        "summary": "This research investigates machine learning algorithms for natural language processing.",
        "key_points": [
            "Machine learning applications",
            "Natural language processing",
            "Algorithm performance",
            "Experimental results"
        ],
        "methodology": "Experimental approach with comparative analysis",
        "contributions": "Novel insights into ML-NLP integration",
        "confidence_score": 0.85
    }

@pytest.fixture
def sample_analysis_data():
    return {
        "word_count": 1500,
        "complexity_score": 0.7,
        "language": "english",
        "topics": ["machine", "learning", "algorithm", "natural", "language"]
    }

def test_mindmap_generation(generator, sample_summary_data, sample_analysis_data):
    """Test basic mindmap generation"""
    result = generator.generate_mindmap(sample_summary_data, sample_analysis_data)
    
    assert "mindmap" in result
    assert "metadata" in result
    assert result["mindmap"]["id"] == "root"
    assert result["mindmap"]["topic"] == "Research Summary"
    assert len(result["mindmap"]["children"]) > 0

def test_mindmap_structure(generator, sample_summary_data, sample_analysis_data):
    """Test mindmap structure correctness"""
    result = generator.generate_mindmap(sample_summary_data, sample_analysis_data)
    mindmap = result["mindmap"]
    
    # Check for expected branches
    child_topics = [child["topic"] for child in mindmap["children"]]
    
    assert "Summary" in child_topics
    assert "Key Points" in child_topics
    assert "Methodology" in child_topics
    assert "Contributions" in child_topics

def test_key_points_processing(generator, sample_summary_data, sample_analysis_data):
    """Test key points branch creation"""
    result = generator.generate_mindmap(sample_summary_data, sample_analysis_data)
    mindmap = result["mindmap"]
    
    # Find key points branch
    key_points_branch = None
    for child in mindmap["children"]:
        if child["topic"] == "Key Points":
            key_points_branch = child
            break
    
    assert key_points_branch is not None
    assert len(key_points_branch["children"]) == len(sample_summary_data["key_points"])

def test_text_truncation(generator):
    """Test text truncation functionality"""
    long_text = "This is a very long text that should be truncated when it exceeds the maximum length limit set for mindmap nodes to ensure readability."
    
    truncated = generator._truncate_text(long_text, 50)
    
    assert len(truncated) <= 50
    assert truncated.endswith("...") if len(long_text) > 50 else True

def test_empty_data_handling(generator):
    """Test mindmap generation with empty data"""
    empty_summary = {"summary": "", "key_points": [], "methodology": "", "contributions": ""}
    empty_analysis = {"topics": [], "word_count": 0}
    
    result = generator.generate_mindmap(empty_summary, empty_analysis)
    
    assert "mindmap" in result
    assert result["mindmap"]["id"] == "root"

def test_export_json(generator, sample_summary_data, sample_analysis_data):
    """Test JSON export functionality"""
    mindmap_result = generator.generate_mindmap(sample_summary_data, sample_analysis_data)
    
    json_export = generator.export_mindmap(mindmap_result, "json")
    
    assert isinstance(json_export, str)
    assert "Research Summary" in json_export

def test_export_mermaid(generator, sample_summary_data, sample_analysis_data):
    """Test Mermaid export functionality"""
    mindmap_result = generator.generate_mindmap(sample_summary_data, sample_analysis_data)
    
    mermaid_export = generator.export_mindmap(mindmap_result, "mermaid")
    
    assert isinstance(mermaid_export, str)
    assert mermaid_export.startswith("mindmap")

def test_metadata_generation(generator, sample_summary_data, sample_analysis_data):
    """Test metadata generation"""
    result = generator.generate_mindmap(sample_summary_data, sample_analysis_data)
    metadata = result["metadata"]
    
    assert "generated_at" in metadata
    assert metadata["word_count"] == sample_analysis_data["word_count"]
    assert metadata["complexity"] == sample_analysis_data["complexity_score"]
    assert metadata["language"] == sample_analysis_data["language"]

def test_error_handling(generator):
    """Test error handling in mindmap generation"""
    # Pass invalid data to trigger error
    invalid_data = None
    
    result = generator.generate_mindmap(invalid_data, {})
    
    assert "error" in result
    assert "mindmap" in result  # Should still return fallback mindmap
