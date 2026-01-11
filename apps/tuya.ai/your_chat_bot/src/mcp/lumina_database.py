"""
Lumina Database Module
Handles all database operations for memory storage and retrieval.
"""

import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, JSON, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import func
import json

Base = declarative_base()


class Memory(Base):
    """Memory model representing a stored voice memory."""
    
    __tablename__ = 'memories'
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    audio_file_path = Column(String, nullable=False)
    transcript = Column(Text, nullable=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    sentiment_score = Column(Float, nullable=False, index=True)
    context_tags = Column(JSON, default=list)
    duration_seconds = Column(Float, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Additional metadata
    day_of_week = Column(Integer, index=True)  # 0=Monday, 6=Sunday
    hour_of_day = Column(Integer, index=True)  # 0-23
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert memory to dictionary."""
        return {
            'id': self.id,
            'audio_file_path': self.audio_file_path,
            'transcript': self.transcript,
            'timestamp': self.timestamp.isoformat(),
            'sentiment_score': self.sentiment_score,
            'context_tags': self.context_tags,
            'duration_seconds': self.duration_seconds,
            'created_at': self.created_at.isoformat(),
            'day_of_week': self.day_of_week,
            'hour_of_day': self.hour_of_day
        }


class LuminaDatabase:
    """Database manager for Lumina memories."""
    
    def __init__(self, database_url: str = "sqlite:///lumina_memories.db"):
        """Initialize database connection."""
        self.engine = create_engine(database_url, echo=False)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine)
    
    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()
    
    def create_memory(
        self,
        audio_file_path: str,
        transcript: str,
        timestamp: datetime,
        sentiment_score: float,
        context_tags: List[str],
        duration_seconds: float
    ) -> Memory:
        """Create and store a new memory."""
        session = self.get_session()
        try:
            memory = Memory(
                audio_file_path=audio_file_path,
                transcript=transcript,
                timestamp=timestamp,
                sentiment_score=sentiment_score,
                context_tags=context_tags,
                duration_seconds=duration_seconds,
                day_of_week=timestamp.weekday(),
                hour_of_day=timestamp.hour
            )
            session.add(memory)
            session.commit()
            session.refresh(memory)
            return memory
        finally:
            session.close()
    
    def get_memory_by_id(self, memory_id: str) -> Optional[Memory]:
        """Retrieve a memory by ID."""
        session = self.get_session()
        try:
            return session.query(Memory).filter(Memory.id == memory_id).first()
        finally:
            session.close()
    
    def get_random_memory(
        self,
        sentiment_threshold: float = 0.0,
        boost_weight: bool = True,
        exponent: float = 2.0
    ) -> Optional[Memory]:
        """
        Get a random memory, optionally weighted by sentiment.
        
        Args:
            sentiment_threshold: Minimum sentiment score
            boost_weight: If True, higher sentiment memories are more likely
            exponent: Weight exponent (higher = more bias toward happy memories)
        """
        session = self.get_session()
        try:
            memories = session.query(Memory).filter(
                Memory.sentiment_score >= sentiment_threshold
            ).all()
            
            if not memories:
                return None
            
            if not boost_weight:
                import random
                return random.choice(memories)
            
            # Weighted random selection
            import random
            weights = [m.sentiment_score ** exponent for m in memories]
            return random.choices(memories, weights=weights, k=1)[0]
        finally:
            session.close()
    
    def get_time_travel_memory(
        self,
        days_ago: int,
        sentiment_threshold: float = 0.0,
        window_days: int = 3
    ) -> Optional[Memory]:
        """
        Get a memory from approximately N days ago (anniversary feature).
        
        Args:
            days_ago: Number of days in the past
            sentiment_threshold: Minimum sentiment score
            window_days: Search window (±days)
        """
        session = self.get_session()
        try:
            target_date = datetime.now() - timedelta(days=days_ago)
            start_date = target_date - timedelta(days=window_days)
            end_date = target_date + timedelta(days=window_days)
            
            memories = session.query(Memory).filter(
                Memory.timestamp.between(start_date, end_date),
                Memory.sentiment_score >= sentiment_threshold
            ).all()
            
            if not memories:
                return None
            
            # Return closest to target date
            memories.sort(key=lambda m: abs((m.timestamp - target_date).total_seconds()))
            return memories[0]
        finally:
            session.close()
    
    def get_most_recent_memory(
        self,
        sentiment_threshold: float = 0.0
    ) -> Optional[Memory]:
        """Get the most recent memory above threshold."""
        session = self.get_session()
        try:
            return session.query(Memory).filter(
                Memory.sentiment_score >= sentiment_threshold
            ).order_by(Memory.timestamp.desc()).first()
        finally:
            session.close()
    
    def get_analytics(
        self,
        time_period: str = "last_month"
    ) -> Dict[str, Any]:
        """
        Generate analytics for a time period.
        
        Args:
            time_period: "last_week", "last_month", "last_year", "all_time"
        """
        session = self.get_session()
        try:
            # Calculate date range
            now = datetime.now()
            if time_period == "last_week":
                start_date = now - timedelta(days=7)
            elif time_period == "last_month":
                start_date = now - timedelta(days=30)
            elif time_period == "last_year":
                start_date = now - timedelta(days=365)
            else:  # all_time
                start_date = datetime.min
            
            # Query memories in range
            memories = session.query(Memory).filter(
                Memory.timestamp >= start_date
            ).all()
            
            if not memories:
                return {
                    "time_period": time_period,
                    "total_memories": 0,
                    "message": "No memories found in this period"
                }
            
            # Calculate metrics
            total_memories = len(memories)
            avg_sentiment = sum(m.sentiment_score for m in memories) / total_memories
            
            # Find peak happiness patterns
            day_sentiments = {}
            hour_sentiments = {}
            
            for memory in memories:
                day = memory.day_of_week
                hour = memory.hour_of_day
                
                if day not in day_sentiments:
                    day_sentiments[day] = []
                day_sentiments[day].append(memory.sentiment_score)
                
                if hour not in hour_sentiments:
                    hour_sentiments[hour] = []
                hour_sentiments[hour].append(memory.sentiment_score)
            
            # Calculate averages
            day_averages = {day: sum(scores) / len(scores) for day, scores in day_sentiments.items()}
            hour_averages = {hour: sum(scores) / len(scores) for hour, scores in hour_sentiments.items()}
            
            peak_day = max(day_averages, key=day_averages.get) if day_averages else None
            peak_hour = max(hour_averages, key=hour_averages.get) if hour_averages else None
            
            # Day names
            day_names = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
            
            return {
                "time_period": time_period,
                "total_memories": total_memories,
                "average_sentiment": round(avg_sentiment, 3),
                "peak_happiness_day": day_names[peak_day] if peak_day is not None else None,
                "peak_happiness_hour": peak_hour,
                "sentiment_distribution": {
                    "very_happy": len([m for m in memories if m.sentiment_score >= 0.8]),
                    "happy": len([m for m in memories if 0.6 <= m.sentiment_score < 0.8]),
                    "neutral": len([m for m in memories if 0.4 <= m.sentiment_score < 0.6]),
                    "low": len([m for m in memories if m.sentiment_score < 0.4])
                }
            }
        finally:
            session.close()
    
    def get_total_count(self) -> int:
        """Get total number of memories."""
        session = self.get_session()
        try:
            return session.query(Memory).count()
        finally:
            session.close()
