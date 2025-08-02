import re
import logging
from typing import Dict, Any, List, Optional
import time

# Try to import NLTK with graceful fallback
try:
    import nltk
    from nltk.tokenize import sent_tokenize, word_tokenize
    from nltk.corpus import stopwords
    NLTK_AVAILABLE = True
    
    # Download required NLTK data if not present
    try:
        nltk.data.find('tokenizers/punkt')
    except LookupError:
        try:
            nltk.download('punkt', quiet=True)
        except Exception:
            pass
    
    try:
        nltk.data.find('tokenizers/punkt_tab')
    except LookupError:
        try:
            nltk.download('punkt_tab', quiet=True)
        except Exception:
            pass
    
    try:
        nltk.data.find('corpora/stopwords')
    except LookupError:
        try:
            nltk.download('stopwords', quiet=True)
        except Exception:
            pass

except ImportError:
    NLTK_AVAILABLE = False
    logging.warning("NLTK not available, using fallback text processing")

logger = logging.getLogger(__name__)

class ContentAnalyzer:
    def __init__(self):
        self.math_patterns = [
            r'\$[^$]+\$',  # LaTeX math mode
            r'\\[a-zA-Z]+',  # LaTeX commands
            r'[α-ωΑ-Ω]',  # Greek letters
            r'\b\d+\.\d+\b',  # Decimal numbers
            r'[∀∃∈∉⊂⊆⊃⊇∪∩∅∞∑∏∫∂∇∆]',  # Math symbols
            r'[≤≥≠≈≡]',  # Comparison operators
        ]
        
        self.code_patterns = [
            r'def\s+\w+\s*\(',  # Python function definition
            r'class\s+\w+\s*:',  # Python class definition
            r'import\s+\w+',  # Import statements
            r'from\s+\w+\s+import',  # From import statements
            r'\w+\s*=\s*\w+\(',  # Function calls/assignments
            r'if\s+.+:',  # If statements
            r'for\s+.+:',  # For loops
            r'while\s+.+:',  # While loops
            r'{\s*\w+:\s*\w+.*}',  # Dictionary/JSON patterns
            r'[\[\](){}]',  # Brackets and braces
        ]
        
        self.thai_pattern = r'[\u0E00-\u0E7F]'  # Thai Unicode range
        
        # Fallback English stop words if NLTK not available
        self.fallback_stopwords = {
            'english': {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them'}
        }

    def analyze_content(self, text: str) -> Dict[str, Any]:
        """Analyze text content with graceful fallback if NLTK unavailable"""
        start_time = time.time()
        
        try:
            if not text or not text.strip():
                return {
                    "word_count": 0,
                    "sentence_count": 0,
                    "primary_type": "general",
                    "language": "english",
                    "has_math": False,
                    "has_code": False,
                    "complexity_score": 0.0,
                    "topics": [],
                    "processing_time": time.time() - start_time
                }
            
            # Basic text analysis
            word_count = self._count_words(text)
            sentence_count = self._count_sentences(text)
            
            # Content type detection
            has_math = self._detect_math_content(text)
            has_code = self._detect_code_content(text)
            
            # Determine primary type
            if has_code:
                primary_type = "code"
            elif has_math:
                primary_type = "mathematical"
            else:
                primary_type = "general"
            
            # Language detection
            language = self._detect_language(text)
            
            # Complexity calculation
            complexity_score = self._calculate_complexity(text, word_count, sentence_count)
            
            # Topic extraction
            topics = self._extract_topics(text, language)
            
            result = {
                "word_count": word_count,
                "sentence_count": sentence_count,
                "primary_type": primary_type,
                "language": language,
                "has_math": has_math,
                "has_code": has_code,
                "complexity_score": complexity_score,
                "topics": topics[:10],  # Top 10 topics
                "processing_time": time.time() - start_time,
                "nltk_available": NLTK_AVAILABLE
            }
            
            logger.info(f"Content analysis completed in {result['processing_time']:.3f}s")
            return result
            
        except Exception as e:
            logger.error(f"Content analysis error: {str(e)}")
            return {
                "error": f"Analysis failed: {str(e)}",
                "word_count": self._count_words(text) if text else 0,
                "primary_type": "general",
                "processing_time": time.time() - start_time
            }
    
    def _count_words(self, text: str) -> int:
        """Count words with fallback method"""
        if not text:
            return 0
        
        if NLTK_AVAILABLE:
            try:
                tokens = word_tokenize(text)
                return len([token for token in tokens if token.isalnum()])
            except Exception:
                pass
        
        # Fallback: simple word counting
        words = re.findall(r'\b\w+\b', text)
        return len(words)
    
    def _count_sentences(self, text: str) -> int:
        """Count sentences with fallback method"""
        if not text:
            return 0
        
        if NLTK_AVAILABLE:
            try:
                sentences = sent_tokenize(text)
                return len(sentences)
            except Exception:
                pass
        
        # Fallback: count sentence ending punctuation
        sentence_endings = re.findall(r'[.!?]+', text)
        return max(len(sentence_endings), 1)
    
    def _detect_math_content(self, text: str) -> bool:
        """Detect mathematical content"""
        for pattern in self.math_patterns:
            if re.search(pattern, text):
                return True
        return False
    
    def _detect_code_content(self, text: str) -> bool:
        """Detect code content"""
        code_indicators = 0
        for pattern in self.code_patterns:
            if re.search(pattern, text):
                code_indicators += 1
        
        # Consider it code if multiple code patterns are found
        return code_indicators >= 2
    
    def _detect_language(self, text: str) -> str:
        """Detect language (Thai vs English)"""
        if not text:
            return "english"
        
        thai_chars = len(re.findall(self.thai_pattern, text))
        total_chars = len([c for c in text if c.isalpha()])
        
        if total_chars == 0:
            return "english"
        
        thai_ratio = thai_chars / total_chars
        return "thai" if thai_ratio > 0.5 else "english"
    
    def _calculate_complexity(self, text: str, word_count: int, sentence_count: int) -> float:
        """Calculate text complexity score"""
        if word_count == 0:
            return 0.0
        
        factors = []
        
        # Average sentence length
        avg_sentence_length = word_count / max(sentence_count, 1)
        sentence_complexity = min(avg_sentence_length / 20.0, 1.0)  # Normalize to 0-1
        factors.append(sentence_complexity)
        
        # Vocabulary complexity (long words)
        if NLTK_AVAILABLE:
            try:
                words = word_tokenize(text)
                long_words = [w for w in words if len(w) > 6 and w.isalpha()]
                vocab_complexity = min(len(long_words) / max(word_count, 1) * 4, 1.0)
            except Exception:
                # Fallback
                words = re.findall(r'\b\w+\b', text)
                long_words = [w for w in words if len(w) > 6]
                vocab_complexity = min(len(long_words) / max(word_count, 1) * 4, 1.0)
        else:
            # Fallback
            words = re.findall(r'\b\w+\b', text)
            long_words = [w for w in words if len(w) > 6]
            vocab_complexity = min(len(long_words) / max(word_count, 1) * 4, 1.0)
        
        factors.append(vocab_complexity)
        
        # Special content complexity
        if self._detect_math_content(text):
            factors.append(0.8)
        elif self._detect_code_content(text):
            factors.append(0.7)
        else:
            factors.append(0.3)
        
        # Character diversity
        unique_chars = len(set(text.lower()))
        char_diversity = min(unique_chars / 50, 1.0)
        factors.append(char_diversity)
        
        return round(sum(factors) / len(factors), 2)
    
    def _extract_topics(self, text: str, language: str) -> List[str]:
        """Extract key topics from text"""
        if not text:
            return []
        
        # Get stop words
        if NLTK_AVAILABLE and language == "english":
            try:
                stop_words = set(stopwords.words('english'))
            except Exception:
                stop_words = self.fallback_stopwords.get('english', set())
        else:
            stop_words = self.fallback_stopwords.get('english', set())
        
        # Extract words
        if NLTK_AVAILABLE:
            try:
                words = word_tokenize(text.lower())
                words = [w for w in words if w.isalpha() and len(w) > 3]
            except Exception:
                words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        else:
            words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
        
        # Filter stop words and count frequency
        filtered_words = [w for w in words if w not in stop_words]
        word_freq = {}
        for word in filtered_words:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        # Return top words by frequency
        sorted_topics = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [topic[0] for topic in sorted_topics[:10]]
