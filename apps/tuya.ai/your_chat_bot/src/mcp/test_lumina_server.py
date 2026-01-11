"""
Lumina MCP Server Test Script
Test the three core MCP tools with sample data.
"""

import asyncio
import logging
import os
from pathlib import Path
from datetime import datetime, timedelta
import sys

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from lumina_mcp_server import get_server

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_lumina_server():
    """Test all Lumina MCP tools."""
    
    logger.info("=" * 60)
    logger.info("🧪 LUMINA MCP SERVER TEST")
    logger.info("=" * 60)
    
    # Initialize server
    server = get_server()
    
    # Test 1: Server Stats
    logger.info("\n📊 Test 1: Server Stats")
    stats = await server.get_stats()
    logger.info(f"Stats: {stats}")
    
    # Test 2: Ingest Memory (requires actual audio file)
    logger.info("\n🎤 Test 2: Memory Ingestion")
    logger.info("Note: This test requires an actual audio file")
    logger.info("Skipping ingestion test - will be tested with real device audio")
    
    # Create a mock memory for testing retrieval
    # (In production, this would come from actual audio ingestion)
    logger.info("\n💾 Creating mock memories for testing...")
    
    # You can manually add test data here if needed
    # For now, we'll test retrieval with empty database
    
    # Test 3: Retrieve Memory
    logger.info("\n🔍 Test 3: Memory Retrieval")
    
    # Test random boost mode
    result = await server.retrieve_memory(
        mode="random_boost",
        sentiment_threshold=0.5
    )
    logger.info(f"Random Boost Result: {result}")
    
    # Test time travel mode
    result = await server.retrieve_memory(
        mode="time_travel",
        days_ago=365,
        sentiment_threshold=0.5
    )
    logger.info(f"Time Travel Result: {result}")
    
    # Test recency mode
    result = await server.retrieve_memory(
        mode="recency",
        sentiment_threshold=0.5
    )
    logger.info(f"Recency Result: {result}")
    
    # Test 4: Joy Metrics
    logger.info("\n📊 Test 4: Joy Metrics")
    
    metrics = await server.get_joy_metrics(time_period="all_time")
    logger.info(f"Metrics: {metrics}")
    
    logger.info("\n" + "=" * 60)
    logger.info("✅ All tests completed!")
    logger.info("=" * 60)
    
    # Instructions for next steps
    logger.info("\n📝 Next Steps:")
    logger.info("1. Record audio on the Tuya device")
    logger.info("2. Send audio to ingest_memory tool")
    logger.info("3. Test retrieval with real memories")
    logger.info("4. Integrate with device shake detection")


async def test_sentiment_and_transcription():
    """Test sentiment analysis and transcription modules."""
    
    logger.info("\n🧪 Testing Sentiment Analysis...")
    
    from lumina_sentiment import get_sentiment_analyzer
    
    analyzer = get_sentiment_analyzer()
    
    test_texts = [
        "I'm so happy and excited about this amazing day!",
        "This is the worst day ever, everything went wrong.",
        "Just another normal day, nothing special.",
        "I love my family so much, feeling blessed and grateful!",
        "Feeling a bit down today, but trying to stay positive."
    ]
    
    for text in test_texts:
        score = analyzer.analyze(text)
        category = analyzer.categorize_sentiment(score)
        logger.info(f"Text: {text[:50]}...")
        logger.info(f"  Score: {score:.3f} ({category})")
    
    logger.info("\n✅ Sentiment analysis test complete!")


if __name__ == "__main__":
    # Run tests
    asyncio.run(test_lumina_server())
    
    # Test sentiment analysis
    asyncio.run(test_sentiment_and_transcription())
