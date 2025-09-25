"""ElevenLabs STT service for high-quality speech-to-text."""

import os
import asyncio
import httpx
from typing import Optional, Union, BinaryIO
from pathlib import Path

from dotenv import load_dotenv

from ..config.logging import VoiceBotLogger


class ElevenLabsSTTService:
    """ElevenLabs STT service for high-quality speech recognition."""
    
    def __init__(self):
        """Initialize ElevenLabs STT service."""
        # Load environment variables
        load_dotenv("elevenlabs_config.env")
        
        self.logger = VoiceBotLogger("ElevenLabsSTT")
        
        # API configuration
        self.api_key = os.getenv("ELEVENLABS_API_KEY")
        self.language = os.getenv("ELEVENLABS_LANGUAGE", "ko")
        
        if not self.api_key:
            raise ValueError("ELEVENLABS_API_KEY not found in environment variables")
        
        # Initialize HTTP client for API calls
        self.http_client = httpx.AsyncClient(
            base_url="https://api.elevenlabs.io/v1",
            headers={
                "xi-api-key": self.api_key,
                "Content-Type": "application/json"
            }
        )
        
        self.logger.logger.info("ElevenLabs STT service initialized")
    
    async def transcribe_audio(
        self, 
        audio_data: Union[bytes, str, Path, BinaryIO],
        language: Optional[str] = None,
        model_id: Optional[str] = None
    ) -> str:
        """
        Convert speech to text using ElevenLabs API.
        
        Args:
            audio_data: Audio data as bytes, file path, or file-like object
            language: Language code (optional)
            model_id: Model ID to use (optional)
            
        Returns:
            Transcribed text
        """
        try:
            self.logger.logger.info(
                "Starting STT transcription",
                language=language or self.language,
                model_id=model_id
            )
            
            # Use provided language or default
            lang = language or self.language
            model = model_id or "whisper-1"  # Default Whisper model
            
            # Prepare audio data
            if isinstance(audio_data, (str, Path)):
                # File path
                with open(audio_data, 'rb') as f:
                    audio_bytes = f.read()
            elif isinstance(audio_data, bytes):
                # Bytes data
                audio_bytes = audio_data
            else:
                # File-like object
                audio_bytes = audio_data.read()
            
            # Make API request for speech-to-text
            files = {"audio": ("audio.wav", audio_bytes, "audio/wav")}
            data = {
                "language": lang,
                "model_id": model
            }
            
            response = await self.http_client.post(
                "/speech-to-text",
                files=files,
                data=data
            )
            
            if response.status_code != 200:
                raise RuntimeError(f"STT API request failed: {response.status_code} - {response.text}")
            
            # Extract text from response
            result = response.json()
            transcribed_text = result.get("text", "")
            
            self.logger.logger.info(
                "STT transcription completed",
                text_length=len(transcribed_text),
                language=lang
            )
            
            return transcribed_text.strip()
            
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="ELEVENLABS_STT_ERROR",
                language=language or self.language
            )
            raise RuntimeError(f"STT transcription failed: {e}")
    
    async def transcribe_file(
        self, 
        file_path: Union[str, Path],
        language: Optional[str] = None,
        model_id: Optional[str] = None
    ) -> str:
        """
        Transcribe audio file to text.
        
        Args:
            file_path: Path to audio file
            language: Language code (optional)
            model_id: Model ID to use (optional)
            
        Returns:
            Transcribed text
        """
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                raise FileNotFoundError(f"Audio file not found: {file_path}")
            
            return await self.transcribe_audio(
                audio_data=str(file_path),
                language=language,
                model_id=model_id
            )
            
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="FILE_TRANSCRIPTION_ERROR",
                file_path=str(file_path)
            )
            raise RuntimeError(f"File transcription failed: {e}")
    
    async def transcribe_bytes(
        self, 
        audio_bytes: bytes,
        language: Optional[str] = None,
        model_id: Optional[str] = None
    ) -> str:
        """
        Transcribe audio bytes to text.
        
        Args:
            audio_bytes: Audio data as bytes
            language: Language code (optional)
            model_id: Model ID to use (optional)
            
        Returns:
            Transcribed text
        """
        try:
            return await self.transcribe_audio(
                audio_data=audio_bytes,
                language=language,
                model_id=model_id
            )
            
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="BYTES_TRANSCRIPTION_ERROR",
                audio_size=len(audio_bytes)
            )
            raise RuntimeError(f"Bytes transcription failed: {e}")
    
    async def get_supported_languages(self) -> list:
        """Get list of supported languages."""
        return [
            "ko", "en", "ja", "zh", "es", "fr", "de", "it", "pt", "ru",
            "ar", "hi", "th", "vi", "tr", "pl", "nl", "sv", "da", "no"
        ]
    
    async def get_available_models(self) -> list:
        """Get list of available STT models."""
        return [
            "whisper-1",
            "whisper-large-v2",
            "whisper-large-v3"
        ]
    
    async def test_connection(self) -> bool:
        """Test ElevenLabs API connection."""
        try:
            # Test with a simple API call
            response = await self.http_client.get("/user")
            return response.status_code == 200
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="STT_CONNECTION_TEST_ERROR"
            )
            return False
    
    async def close(self):
        """Close HTTP client."""
        if self.http_client:
            await self.http_client.aclose()
    
    def get_default_language(self) -> str:
        """Get default language."""
        return self.language
    
    async def get_transcription_confidence(self, audio_data: Union[bytes, str, Path]) -> float:
        """
        Get confidence score for transcription.
        Note: This is a placeholder - ElevenLabs might not provide confidence scores directly.
        """
        try:
            # This would need to be implemented based on ElevenLabs API capabilities
            # For now, return a default confidence score
            return 0.95
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="CONFIDENCE_SCORE_ERROR"
            )
            return 0.0
