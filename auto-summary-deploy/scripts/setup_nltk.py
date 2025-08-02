#!/usr/bin/env python3
"""Setup script to download required NLTK data"""

import nltk
import os

def setup_nltk_data():
    """Download required NLTK data"""
    print("Setting up NLTK data...")
    
    # List of required NLTK data
    required_data = [
        'punkt',
        'punkt_tab', 
        'stopwords'
    ]
    
    for data_name in required_data:
        try:
            print(f"Downloading {data_name}...")
            nltk.download(data_name, quiet=True)
            print(f"✅ {data_name} downloaded successfully")
        except Exception as e:
            print(f"❌ Failed to download {data_name}: {e}")
    
    print("\n🎉 NLTK setup completed!")

if __name__ == "__main__":
    setup_nltk_data()
