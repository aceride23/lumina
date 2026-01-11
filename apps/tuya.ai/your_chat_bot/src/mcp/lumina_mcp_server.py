"""
Lumina MCP Server
Main server implementing the three core MCP tools for the Lumina digital time capsule.

Tools:
1. ingest_memory - Process and store voice memories
2. retrieve_memory - Retrieve memories based on mode and sentiment
3. get_joy_metrics - Generate analytics and insights
"""

import asyncio
import logging
import os
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent.parent / "mcp_server/tuya-mcp-sdk/mcp-python/src"))

from lumina_database import LuminaDatabase, Memory
from lumina_sentiment import get_sentiment_analyzer
from lumina_audio_processor import get_audio_processor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('lumina_mcp_server.log', mode='a')
    ]
)
logger = logging.getLogger(__name__)


class LuminaMCPServer:
    """Lumina MCP Server - Warm Tech for Mental Health."""
    
    def __init__(self, config_path: str = "lumina_config.json"):
        """Initialize Lumina MCP server."""
        logger.info("🌟 Initializing Lumina MCP Server...")
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Initialize components
        self.db = LuminaDatabase(self.config['storage']['database_url'])
        self.sentiment_analyzer = get_sentiment_analyzer(
            model_name=self.config['sentiment']['model']
        )
        self.audio_processor = get_audio_processor(
            whisper_model=self.config['speech_to_text']['model'],
            language=self.config['speech_to_text']['language']
        )
        
        # Create audio storage directory
        self.audio_storage_path = Path(self.config['storage']['audio_storage_path'])
        self.audio_storage_path.mkdir(parents=True, exist_ok=True)
        
        logger.info("✅ Lumina MCP Server initialized successfully")
    
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            logger.info(f"Loaded configuration from: {config_path}")
            return config
        except FileNotFoundError:
            logger.warning(f"Config file not found: {config_path}, using defaults")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"Failed to load config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration."""
        return {
            "sentiment": {
                "model": "distilbert-base-uncased-finetuned-sst-2-english",
                "joy_threshold": 0.7,
                "archive_threshold": 0.5
            },
            "audio": {
                "max_duration_seconds": 120,
                "format": "wav",
                "sample_rate": 16000
            },
            "speech_to_text": {
                "model": "base",
                "language": "en"
            },
            "retrieval": {
                "default_mode": "random_boost",
                "boost_weight_exponent": 2.0,
                "time_travel_window_days": 3
            },
            "storage": {
                "database_url": "sqlite:///lumina_memories.db",
                "audio_storage_path": "./audio_memories"
            }
        }
    
    def _generate_context_tags(self, timestamp: datetime, transcript: str) -> List[str]:
        """Generate context tags based on timestamp and content."""
        tags = []
        
        # Time-based tags
        hour = timestamp.hour
        if 5 <= hour < 12:
            tags.append("morning")
        elif 12 <= hour < 17:
            tags.append("afternoon")
        elif 17 <= hour < 21:
            tags.append("evening")
        else:
            tags.append("late_night")
        
        # Day-based tags
        day_of_week = timestamp.weekday()
        if day_of_week < 5:
            tags.append("weekday")
        else:
            tags.append("weekend")
        
        # Content-based tags (simple keyword matching)
        transcript_lower = transcript.lower()
        
        keywords = {
            "win": ["achieved", "accomplished", "success", "won", "proud", "excited"],
            "family": ["family", "mom", "dad", "sister", "brother", "kids", "children"],
            "work": ["work", "job", "project", "meeting", "boss", "colleague"],
            "love": ["love", "relationship", "partner", "boyfriend", "girlfriend", "spouse"],
            "health": ["exercise", "workout", "healthy", "doctor", "fitness"],
            "gratitude": ["grateful", "thankful", "blessed", "appreciate", "lucky"]
        }
        
        for tag, words in keywords.items():
            if any(word in transcript_lower for word in words):
                tags.append(tag)
        
        return tags
    
    async def ingest_memory(
        self,
        audio_input: str,
        timestamp: Optional[str] = None,
        context_tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Tool: ingest_memory
        
        Process raw user audio, analyze sentiment, and store with temporal data.
        
        Args:
            audio_input: Path to audio file or base64 encoded audio
            timestamp: ISO 8601 timestamp (defaults to now)
            context_tags: Optional manual tags
            
        Returns:
            Dictionary with success status, memory_id, and metadata
        """
        logger.info("🎤 Processing new memory ingestion...")
        
        try:
            # Parse timestamp
            if timestamp:
                try:
                    memory_timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                except Exception as e:
                    logger.warning(f"Invalid timestamp format: {e}, using current time")
                    memory_timestamp = datetime.now()
            else:
                memory_timestamp = datetime.now()
            
            # Validate audio file
            if not os.path.exists(audio_input):
                return {
                    "success": False,
                    "error": f"Audio file not found: {audio_input}"
                }
            
            # Validate audio
            is_valid, error_msg = self.audio_processor.validate_audio(
                audio_input,
                max_duration=self.config['audio']['max_duration_seconds']
            )
            
            if not is_valid:
                return {
                    "success": False,
                    "error": f"Audio validation failed: {error_msg}"
                }
            
            # Get audio duration
            duration = self.audio_processor.get_audio_duration(audio_input)
            
            # Transcribe audio
            logger.info("📝 Transcribing audio...")
            transcript = self.audio_processor.transcribe(audio_input)
            
            if not transcript or transcript.startswith("["):
                logger.warning("Transcription failed or empty")
                transcript = "[No transcript available]"
            
            # Analyze sentiment
            logger.info("💭 Analyzing sentiment...")
            sentiment_score = self.sentiment_analyzer.analyze(transcript)
            
            # Generate context tags
            auto_tags = self._generate_context_tags(memory_timestamp, transcript)
            if context_tags:
                all_tags = list(set(auto_tags + context_tags))
            else:
                all_tags = auto_tags
            
            # Save audio to storage
            audio_filename = f"memory_{memory_timestamp.strftime('%Y%m%d_%H%M%S')}.wav"
            audio_storage_path = self.audio_storage_path / audio_filename
            
            # Copy audio file to storage
            import shutil
            shutil.copy2(audio_input, audio_storage_path)
            
            # Store in database
            logger.info("💾 Storing memory in database...")
            memory = self.db.create_memory(
                audio_file_path=str(audio_storage_path),
                transcript=transcript,
                timestamp=memory_timestamp,
                sentiment_score=sentiment_score,
                context_tags=all_tags,
                duration_seconds=duration
            )
            
            # Categorize sentiment
            category = self.sentiment_analyzer.categorize_sentiment(sentiment_score)
            
            logger.info(f"✅ Memory ingested successfully: {memory.id}")
            logger.info(f"   Sentiment: {sentiment_score:.3f} ({category})")
            logger.info(f"   Tags: {', '.join(all_tags)}")
            
            return {
                "success": True,
                "memory_id": memory.id,
                "sentiment_score": sentiment_score,
                "sentiment_category": category,
                "context_tags": all_tags,
                "transcript_preview": transcript[:100] + "..." if len(transcript) > 100 else transcript,
                "duration_seconds": duration,
                "timestamp": memory_timestamp.isoformat()
            }
            
        except Exception as e:
            logger.error(f"❌ Memory ingestion failed: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    async def retrieve_memory(
        self,
        mode: str = "random_boost",
        sentiment_threshold: float = 0.7,
        days_ago: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Tool: retrieve_memory
        
        Fetch a memory based on sentiment match and temporal relevance.
        
        Args:
            mode: "random_boost", "time_travel", or "recency"
            sentiment_threshold: Minimum happiness score (0.0-1.0)
            days_ago: For time_travel mode, how many days back
            
        Returns:
            Dictionary with memory data or error
        """
        logger.info(f"🔍 Retrieving memory (mode: {mode}, threshold: {sentiment_threshold})")
        
        try:
            memory: Optional[Memory] = None
            
            if mode == "random_boost":
                memory = self.db.get_random_memory(
                    sentiment_threshold=sentiment_threshold,
                    boost_weight=True,
                    exponent=self.config['retrieval']['boost_weight_exponent']
                )
            
            elif mode == "time_travel":
                if days_ago is None:
                    days_ago = 365  # Default to 1 year ago
                
                memory = self.db.get_time_travel_memory(
                    days_ago=days_ago,
                    sentiment_threshold=sentiment_threshold,
                    window_days=self.config['retrieval']['time_travel_window_days']
                )
            
            elif mode == "recency":
                memory = self.db.get_most_recent_memory(
                    sentiment_threshold=sentiment_threshold
                )
            
            else:
                return {
                    "success": False,
                    "error": f"Invalid mode: {mode}. Use 'random_boost', 'time_travel', or 'recency'"
                }
            
            if memory is None:
                logger.warning("No memory found matching criteria")
                return {
                    "success": False,
                    "error": "No memory found matching the criteria",
                    "suggestion": "Try lowering the sentiment_threshold or using a different mode"
                }
            
            # Calculate how long ago this memory was
            time_diff = datetime.now() - memory.timestamp
            days_diff = time_diff.days
            
            logger.info(f"✅ Retrieved memory: {memory.id}")
            logger.info(f"   From {days_diff} days ago")
            logger.info(f"   Sentiment: {memory.sentiment_score:.3f}")
            
            return {
                "success": True,
                "memory_id": memory.id,
                "audio_file_path": memory.audio_file_path,
                "transcript": memory.transcript,
                "sentiment_score": memory.sentiment_score,
                "sentiment_category": self.sentiment_analyzer.categorize_sentiment(memory.sentiment_score),
                "context_tags": memory.context_tags,
                "timestamp": memory.timestamp.isoformat(),
                "days_ago": days_diff,
                "duration_seconds": memory.duration_seconds,
                "message": f"Memory from {days_diff} days ago" if days_diff > 0 else "Memory from today"
            }
            
        except Exception as e:
            logger.error(f"❌ Memory retrieval failed: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_joy_metrics(
        self,
        time_period: str = "last_month"
    ) -> Dict[str, Any]:
        """
        Tool: get_joy_metrics
        
        Returns metadata about when the user is happiest.
        
        Args:
            time_period: "last_week", "last_month", "last_year", or "all_time"
            
        Returns:
            Dictionary with analytics and insights
        """
        logger.info(f"📊 Generating joy metrics for: {time_period}")
        
        try:
            analytics = self.db.get_analytics(time_period)
            
            # Add insights
            if analytics.get('total_memories', 0) >= self.config['analytics']['min_memories_for_insights']:
                insights = []
                
                # Peak day insight
                if analytics.get('peak_happiness_day'):
                    insights.append(
                        f"You're happiest on {analytics['peak_happiness_day']}s"
                    )
                
                # Peak hour insight
                if analytics.get('peak_happiness_hour') is not None:
                    hour = analytics['peak_happiness_hour']
                    if 5 <= hour < 12:
                        time_of_day = "morning"
                    elif 12 <= hour < 17:
                        time_of_day = "afternoon"
                    elif 17 <= hour < 21:
                        time_of_day = "evening"
                    else:
                        time_of_day = "late night"
                    
                    insights.append(
                        f"Your happiest memories are from the {time_of_day}"
                    )
                
                # Sentiment distribution insight
                dist = analytics.get('sentiment_distribution', {})
                very_happy_count = dist.get('very_happy', 0)
                total = analytics.get('total_memories', 1)
                
                if very_happy_count > 0:
                    percentage = (very_happy_count / total) * 100
                    insights.append(
                        f"{percentage:.0f}% of your memories are very happy (0.8+ sentiment)"
                    )
                
                analytics['insights'] = insights
            else:
                analytics['insights'] = [
                    f"Record at least {self.config['analytics']['min_memories_for_insights']} memories to unlock insights"
                ]
            
            logger.info(f"✅ Generated metrics: {analytics.get('total_memories', 0)} memories analyzed")
            
            return {
                "success": True,
                **analytics
            }
            
        except Exception as e:
            logger.error(f"❌ Analytics generation failed: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get server statistics."""
        total_memories = self.db.get_total_count()
        
        return {
            "server": "Lumina MCP Server",
            "version": "1.0.0",
            "total_memories": total_memories,
            "status": "running"
        }


# Main server instance
_server: Optional[LuminaMCPServer] = None


def get_server(config_path: str = "lumina_config.json") -> LuminaMCPServer:
    """Get or create server singleton."""
    global _server
    
    if _server is None:
        _server = LuminaMCPServer(config_path)
    
    return _server


async def main():
    """Main entry point for testing."""
    logger.info("🌟 Starting Lumina MCP Server...")
    
    server = get_server()
    stats = await server.get_stats()
    
    logger.info(f"Server Stats: {stats}")
    logger.info("Server ready for MCP tool calls!")
    
    # Keep server running
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("👋 Shutting down Lumina MCP Server...")


if __name__ == "__main__":
    asyncio.run(main())
