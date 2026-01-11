"""
Lumina Audio Processing Module
Handles audio file processing and speech-to-text conversion.
"""

import logging
import os
import tempfile
from pathlib import Path
from typing import Optional, Tuple
import wave

logger = logging.getLogger(__name__)

# Try to import audio libraries
try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    logger.warning("Whisper not available. Install with: pip install openai-whisper")

try:
    import librosa
    import soundfile as sf
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False
    logger.warning("Librosa not available. Install with: pip install librosa soundfile")


class AudioProcessor:
    """Audio processing and speech-to-text conversion."""
    
    def __init__(
        self,
        whisper_model: str = "base",
        language: str = "en",
        sample_rate: int = 16000
    ):
        """
        Initialize audio processor.
        
        Args:
            whisper_model: Whisper model size (tiny, base, small, medium, large)
            language: Language code for transcription
            sample_rate: Target sample rate for processing
        """
        self.whisper_model_name = whisper_model
        self.language = language
        self.sample_rate = sample_rate
        self.model = None
        
        if WHISPER_AVAILABLE:
            logger.info(f"Loading Whisper model: {whisper_model}")
            try:
                self.model = whisper.load_model(whisper_model)
                logger.info("Whisper model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {e}")
        else:
            logger.warning("Whisper not available - transcription will not work")
    
    def transcribe(self, audio_path: str) -> str:
        """
        Transcribe audio file to text.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Transcribed text
        """
        if not WHISPER_AVAILABLE or self.model is None:
            logger.error("Whisper model not available")
            return "[Transcription unavailable]"
        
        if not os.path.exists(audio_path):
            logger.error(f"Audio file not found: {audio_path}")
            return "[Audio file not found]"
        
        try:
            logger.info(f"Transcribing audio: {audio_path}")
            result = self.model.transcribe(
                audio_path,
                language=self.language,
                fp16=False  # Use FP32 for CPU compatibility
            )
            
            text = result['text'].strip()
            logger.info(f"Transcription complete: {len(text)} characters")
            return text
            
        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            return f"[Transcription error: {str(e)}]"
    
    def get_audio_duration(self, audio_path: str) -> float:
        """
        Get duration of audio file in seconds.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Duration in seconds
        """
        try:
            if LIBROSA_AVAILABLE:
                duration = librosa.get_duration(path=audio_path)
                return duration
            else:
                # Fallback to wave module for WAV files
                with wave.open(audio_path, 'r') as wav_file:
                    frames = wav_file.getnframes()
                    rate = wav_file.getframerate()
                    duration = frames / float(rate)
                    return duration
        except Exception as e:
            logger.error(f"Failed to get audio duration: {e}")
            return 0.0
    
    def convert_audio_format(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        target_format: str = "wav"
    ) -> str:
        """
        Convert audio to target format.
        
        Args:
            input_path: Input audio file path
            output_path: Output path (auto-generated if None)
            target_format: Target format (wav, mp3, etc.)
            
        Returns:
            Path to converted file
        """
        if not LIBROSA_AVAILABLE:
            logger.warning("Librosa not available - cannot convert audio format")
            return input_path
        
        try:
            # Load audio
            audio, sr = librosa.load(input_path, sr=self.sample_rate)
            
            # Generate output path if not provided
            if output_path is None:
                input_stem = Path(input_path).stem
                output_path = str(Path(tempfile.gettempdir()) / f"{input_stem}.{target_format}")
            
            # Save in target format
            sf.write(output_path, audio, sr)
            logger.info(f"Converted audio: {input_path} -> {output_path}")
            
            return output_path
            
        except Exception as e:
            logger.error(f"Audio conversion failed: {e}")
            return input_path
    
    def validate_audio(self, audio_path: str, max_duration: float = 120.0) -> Tuple[bool, str]:
        """
        Validate audio file.
        
        Args:
            audio_path: Path to audio file
            max_duration: Maximum allowed duration in seconds
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not os.path.exists(audio_path):
            return False, "Audio file does not exist"
        
        if os.path.getsize(audio_path) == 0:
            return False, "Audio file is empty"
        
        try:
            duration = self.get_audio_duration(audio_path)
            
            if duration == 0:
                return False, "Audio duration is zero"
            
            if duration > max_duration:
                return False, f"Audio too long ({duration:.1f}s > {max_duration}s)"
            
            return True, "Valid"
            
        except Exception as e:
            return False, f"Validation error: {str(e)}"
    
    def save_audio_from_bytes(
        self,
        audio_bytes: bytes,
        output_path: str,
        format: str = "wav"
    ) -> bool:
        """
        Save audio bytes to file.
        
        Args:
            audio_bytes: Raw audio data
            output_path: Where to save the file
            format: Audio format
            
        Returns:
            Success status
        """
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            with open(output_path, 'wb') as f:
                f.write(audio_bytes)
            
            logger.info(f"Saved audio to: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save audio: {e}")
            return False


# Singleton instance
_audio_processor: Optional[AudioProcessor] = None


def get_audio_processor(
    whisper_model: str = "base",
    language: str = "en"
) -> AudioProcessor:
    """Get or create audio processor singleton."""
    global _audio_processor
    
    if _audio_processor is None:
        _audio_processor = AudioProcessor(whisper_model, language)
    
    return _audio_processor


def transcribe_audio(audio_path: str) -> str:
    """
    Quick transcription function.
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        Transcribed text
    """
    processor = get_audio_processor()
    return processor.transcribe(audio_path)
