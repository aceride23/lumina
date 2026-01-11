# Lumina MCP System

**"Warm Tech" - A Digital Time Capsule for Mental Health**

## Overview

Lumina transforms the Tuya T5AI device into an emotional memory vault. Instead of scrolling through anxiety-inducing feeds, you shake a beautiful retro radio to hear a happy memory from your past self.

## Architecture

### Two-Layer System

1. **Python MCP Server** (AI/Cloud Layer)
   - Speech-to-Text (Whisper)
   - Sentiment Analysis (DistilBERT)
   - Database (SQLite/PostgreSQL)
   - Analytics Engine

2. **Device Layer** (C/Tuya T5AI)
   - Audio capture via microphone
   - Shake detection via QMI8658 IMU
   - Audio playback via speaker
   - LED animations
   - Display feedback

## Files Created

### Python MCP Server
- `lumina_mcp_server.py` - Main server with 3 core tools
- `lumina_database.py` - SQLAlchemy ORM for memory storage
- `lumina_sentiment.py` - Sentiment analysis using transformers
- `lumina_audio_processor.py` - Audio processing and STT
- `lumina_config.json` - Configuration file
- `requirements.txt` - Python dependencies
- `test_lumina_server.py` - Test script

### Device Integration
- `app_mcp.c` - Updated with 3 Lumina MCP tools
- `app_mcp.h` - Header file (no changes needed)

## The Three Core MCPs

### 1. Ingestion MCP (`ingest_memory`)
**Purpose**: Process and store voice memories

**Flow**:
1. Device captures audio → sends to Python server
2. Server transcribes audio (Whisper)
3. Server analyzes sentiment (0.0-1.0 scale)
4. Server generates context tags (time of day, keywords)
5. Server stores in database with timestamp
6. Returns memory_id and metadata

**Device Tool**: `lumina.memory.capture`
- Parameters: `duration_seconds` (1-120)
- Triggers audio recording on device
- Sends audio file to Python server

### 2. Retrieval MCP (`retrieve_memory`)
**Purpose**: Fetch memories based on mode and sentiment

**Three Modes**:
- **random_boost**: Weighted random (happier memories more likely)
- **time_travel**: Anniversary feature (memories from N days ago)
- **recency**: Most recent memory above threshold

**Device Tool**: `lumina.memory.playback`
- Parameters: `mode`, `sentiment_threshold`, `days_ago`
- Requests memory from Python server
- Plays audio through speaker
- Triggers LED animations

### 3. Analytics MCP (`get_joy_metrics`)
**Purpose**: Generate insights about happiness patterns

**Metrics**:
- Total memories
- Average sentiment
- Peak happiness day/hour
- Sentiment distribution
- Personalized insights

**Device Tool**: `lumina.analytics.get`
- Parameters: `time_period` (last_week, last_month, etc.)
- Displays insights on screen

## Setup Instructions

### 1. Install Python Dependencies

```bash
cd /Users/lisalo/TuyaFinal/apps/tuya.ai/your_chat_bot/src/mcp
pip install -r requirements.txt
```

**Note**: First installation will download AI models (~500MB):
- Whisper base model (~140MB)
- DistilBERT sentiment model (~250MB)

### 2. Configure the Server

Edit `lumina_config.json` to customize:
- Sentiment thresholds
- Audio settings
- Database location
- Storage paths

### 3. Run the Python MCP Server

```bash
python lumina_mcp_server.py
```

The server will:
- Initialize database
- Load AI models
- Create audio storage directory
- Start listening for MCP tool calls

### 4. Test the Server

```bash
python test_lumina_server.py
```

This will test:
- Sentiment analysis
- Database operations
- All three MCP tools

### 5. Build and Flash Device Code

```bash
cd /Users/lisalo/TuyaFinal/apps/tuya.ai/your_chat_bot
tos.py build
tos.py flash
tos.py monitor
```

The device will now have three new MCP tools available:
- `lumina.memory.capture`
- `lumina.memory.playback`
- `lumina.analytics.get`

## Usage Examples

### Capture a Memory

**Via MCP Tool**:
```json
{
  "tool": "lumina.memory.capture",
  "parameters": {
    "duration_seconds": 15
  }
}
```

**What Happens**:
1. Device records 15 seconds of audio
2. Sends to Python server
3. Server transcribes and analyzes sentiment
4. Stores in database
5. Returns: `{"success": true, "memory_id": "...", "sentiment_score": 0.85}`

### Retrieve a Happy Memory

**Via MCP Tool**:
```json
{
  "tool": "lumina.memory.playback",
  "parameters": {
    "mode": "random_boost",
    "sentiment_threshold": 0.7
  }
}
```

**What Happens**:
1. Server finds a happy memory (weighted random)
2. Returns audio file path
3. Device downloads and plays audio
4. LED glows based on sentiment color

### Get Anniversary Memory

**Via MCP Tool**:
```json
{
  "tool": "lumina.memory.playback",
  "parameters": {
    "mode": "time_travel",
    "days_ago": 365,
    "sentiment_threshold": 0.6
  }
}
```

**What Happens**:
1. Server searches for memories from ~1 year ago (±3 days)
2. Returns closest happy memory
3. Device plays: "On this day last year, you recorded this..."

### View Joy Metrics

**Via MCP Tool**:
```json
{
  "tool": "lumina.analytics.get",
  "parameters": {
    "time_period": "last_month"
  }
}
```

**Returns**:
```json
{
  "success": true,
  "total_memories": 45,
  "average_sentiment": 0.72,
  "peak_happiness_day": "Friday",
  "peak_happiness_hour": 19,
  "insights": [
    "You're happiest on Fridays",
    "Evening recordings are more positive"
  ]
}
```

## Database Schema

```python
Memory {
    id: UUID
    audio_file_path: str
    transcript: str
    timestamp: datetime (ISO 8601)
    sentiment_score: float (0.0-1.0)
    context_tags: list[str]
    duration_seconds: float
    day_of_week: int (0-6)
    hour_of_day: int (0-23)
    created_at: datetime
}
```

## Next Steps (TODO)

### Device Integration
- [ ] Implement actual audio capture in `__lumina_capture_memory()`
- [ ] Add HTTP/MQTT client to communicate with Python server
- [ ] Implement audio playback in `__lumina_playback_memory()`
- [ ] Add shake detection trigger for playback
- [ ] Implement LED animations based on sentiment
- [ ] Add display integration for analytics

### Python Server
- [ ] Deploy server (local network or cloud)
- [ ] Add authentication/security
- [ ] Implement cloud backup
- [ ] Add web dashboard for viewing memories
- [ ] Optimize model loading time

### Features
- [ ] Multi-user support
- [ ] Voice-based search ("Find memories about family")
- [ ] Export memories to audio files
- [ ] Share memories with loved ones
- [ ] Scheduled playback ("Every morning at 8am")

## Troubleshooting

### Python Server Issues

**Models not downloading**:
```bash
# Manually download models
python -c "import whisper; whisper.load_model('base')"
python -c "from transformers import pipeline; pipeline('sentiment-analysis')"
```

**Database errors**:
```bash
# Reset database
rm lumina_memories.db
python lumina_mcp_server.py  # Will recreate
```

### Device Issues

**MCP tools not appearing**:
- Check `tos.py monitor` logs for "app_mcp_init success (with Lumina tools)"
- Verify MQTT connection is established

**Audio not recording**:
- Check microphone permissions
- Verify `ai_audio` module is initialized

## Technical Details

### Sentiment Scoring

The sentiment analyzer returns scores from 0.0 to 1.0:
- **0.0-0.4**: Sad/negative
- **0.4-0.6**: Neutral
- **0.6-0.8**: Happy
- **0.8-1.0**: Very happy

Memories with scores ≥ 0.7 go into the "Joy Bank" for easy retrieval.

### Context Tags

Auto-generated tags include:
- **Time**: morning, afternoon, evening, late_night
- **Day**: weekday, weekend
- **Content**: win, family, work, love, health, gratitude (keyword-based)

### Retrieval Weighting

In `random_boost` mode, memory selection probability = `sentiment_score^2`

This means:
- 0.9 sentiment → 81% weight
- 0.7 sentiment → 49% weight
- 0.5 sentiment → 25% weight

Happy memories are ~3x more likely to be selected!

## Credits

Built for the Lumina project - "Warm Tech" for mental health.

**Technologies**:
- Tuya T5AI IoT Platform
- OpenAI Whisper (Speech-to-Text)
- HuggingFace Transformers (Sentiment Analysis)
- SQLAlchemy (Database ORM)
- Python asyncio (Server framework)

---

**Remember**: This isn't just a voice recorder. It's a backup drive for your mental health. 💙
