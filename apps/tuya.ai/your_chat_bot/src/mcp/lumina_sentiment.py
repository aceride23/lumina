"""
Lumina Sentiment Analysis Module
Analyzes emotional content of transcribed text.
"""

import logging
from typing import Optional, Dict, Any
from transformers import pipeline, AutoTokenizer, AutoModelForSequenceClassification
import torch

logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    """Sentiment analyzer using HuggingFace transformers."""
    
    def __init__(
        self,
        model_name: str = "distilbert-base-uncased-finetuned-sst-2-english",
        use_gpu: bool = False
    ):
        """
        Initialize sentiment analyzer.
        
        Args:
            model_name: HuggingFace model name
            use_gpu: Whether to use GPU acceleration
        """
        self.model_name = model_name
        self.device = 0 if use_gpu and torch.cuda.is_available() else -1
        
        logger.info(f"Loading sentiment model: {model_name}")
        logger.info(f"Using device: {'GPU' if self.device == 0 else 'CPU'}")
        
        try:
            self.classifier = pipeline(
                "sentiment-analysis",
                model=model_name,
                device=self.device
            )
            logger.info("Sentiment model loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load sentiment model: {e}")
            raise
    
    def analyze(self, text: str) -> float:
        """
        Analyze sentiment of text and return score 0.0-1.0.
        
        Args:
            text: Text to analyze
            
        Returns:
            Sentiment score (0.0 = very negative, 1.0 = very positive)
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for sentiment analysis")
            return 0.5  # Neutral
        
        try:
            result = self.classifier(text[:512])[0]  # Limit to 512 chars
            
            # Convert to 0.0-1.0 scale
            label = result['label']
            score = result['score']
            
            if label == 'POSITIVE':
                # Map 0.5-1.0 to positive range
                normalized_score = 0.5 + (score * 0.5)
            else:  # NEGATIVE
                # Map 0.0-0.5 to negative range
                normalized_score = 0.5 - (score * 0.5)
            
            logger.debug(f"Sentiment: {label} ({score:.3f}) -> {normalized_score:.3f}")
            return normalized_score
            
        except Exception as e:
            logger.error(f"Sentiment analysis failed: {e}")
            return 0.5  # Return neutral on error
    
    def analyze_with_details(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment and return detailed results.
        
        Args:
            text: Text to analyze
            
        Returns:
            Dictionary with score, label, and confidence
        """
        if not text or not text.strip():
            return {
                'score': 0.5,
                'label': 'NEUTRAL',
                'confidence': 0.0,
                'raw_text': text
            }
        
        try:
            result = self.classifier(text[:512])[0]
            label = result['label']
            confidence = result['score']
            
            # Normalize score
            if label == 'POSITIVE':
                normalized_score = 0.5 + (confidence * 0.5)
            else:
                normalized_score = 0.5 - (confidence * 0.5)
            
            return {
                'score': normalized_score,
                'label': label,
                'confidence': confidence,
                'raw_text': text[:100] + '...' if len(text) > 100 else text
            }
            
        except Exception as e:
            logger.error(f"Detailed sentiment analysis failed: {e}")
            return {
                'score': 0.5,
                'label': 'ERROR',
                'confidence': 0.0,
                'error': str(e)
            }
    
    def categorize_sentiment(self, score: float) -> str:
        """
        Categorize sentiment score into human-readable category.
        
        Args:
            score: Sentiment score (0.0-1.0)
            
        Returns:
            Category string
        """
        if score >= 0.8:
            return "very_happy"
        elif score >= 0.6:
            return "happy"
        elif score >= 0.4:
            return "neutral"
        else:
            return "sad"


# Singleton instance
_sentiment_analyzer: Optional[SentimentAnalyzer] = None


def get_sentiment_analyzer(
    model_name: str = "distilbert-base-uncased-finetuned-sst-2-english",
    use_gpu: bool = False
) -> SentimentAnalyzer:
    """Get or create sentiment analyzer singleton."""
    global _sentiment_analyzer
    
    if _sentiment_analyzer is None:
        _sentiment_analyzer = SentimentAnalyzer(model_name, use_gpu)
    
    return _sentiment_analyzer


def analyze_sentiment(text: str) -> float:
    """
    Quick sentiment analysis function.
    
    Args:
        text: Text to analyze
        
    Returns:
        Sentiment score (0.0-1.0)
    """
    analyzer = get_sentiment_analyzer()
    return analyzer.analyze(text)
