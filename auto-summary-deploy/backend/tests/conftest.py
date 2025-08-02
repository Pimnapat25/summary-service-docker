import pytest
import nltk
import os
import tempfile

# Set up NLTK data directory for tests
@pytest.fixture(autouse=True, scope='session')
def setup_nltk():
    """Setup NLTK data for testing"""
    try:
        # Create a temporary directory for NLTK data
        nltk_data_dir = tempfile.mkdtemp()
        nltk.data.path.append(nltk_data_dir)
        
        # Download required NLTK data
        try:
            nltk.download('punkt', download_dir=nltk_data_dir, quiet=True)
            nltk.download('punkt_tab', download_dir=nltk_data_dir, quiet=True)
            nltk.download('stopwords', download_dir=nltk_data_dir, quiet=True)
        except Exception as e:
            print(f"Warning: Could not download NLTK data: {e}")
            
    except Exception as e:
        print(f"Warning: NLTK setup failed: {e}")
    
    yield
    
    # Cleanup is automatic with tempfile
