"""ElevenLabs TTS service for high-quality text-to-speech."""

import os
import io
import asyncio
import httpx
from typing import Optional, Union
from pathlib import Path

from dotenv import load_dotenv

from ..config.logging import VoiceBotLogger


class ElevenLabsTTSService:
    """ElevenLabs TTS service for high-quality speech synthesis."""
    
    def __init__(self):
        """Initialize ElevenLabs TTS service."""
        # Load environment variables
        load_dotenv("elevenlabs_config.env")
        
        self.logger = VoiceBotLogger("ElevenLabsTTS")
        
        # API configuration
        self.api_key = os.getenv("ELEVENLABS_API_KEY")
        self.voice_id = os.getenv("ELEVENLABS_VOICE_ID", "21m00Tcm4TlvDq8ikWAM")
        self.model_id = os.getenv("ELEVENLABS_MODEL_ID", "eleven_multilingual_v2")
        self.output_format = os.getenv("ELEVENLABS_OUTPUT_FORMAT", "mp3_44100_128")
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
        
        self.logger.logger.info("ElevenLabs TTS service initialized")
    
    async def synthesize_speech(
        self, 
        text: str, 
        voice_id: Optional[str] = None,
        model_id: Optional[str] = None,
        output_format: Optional[str] = None,
        language: Optional[str] = None
    ) -> bytes:
        """
        Convert text to speech using ElevenLabs API.
        
        Args:
            text: Text to convert to speech
            voice_id: Voice ID to use (optional)
            model_id: Model ID to use (optional)
            output_format: Output format (optional)
            language: Language code (optional)
            
        Returns:
            Audio data as bytes
        """
        try:
            self.logger.logger.info(
                "Starting TTS synthesis",
                text_length=len(text),
                voice_id=voice_id or self.voice_id,
                model_id=model_id or self.model_id
            )
            
            # Use provided parameters or defaults
            voice = voice_id or self.voice_id
            model = model_id or self.model_id
            format_type = output_format or self.output_format
            lang = language or self.language
            
            # Prepare request data
            request_data = {
                "text": text,
                "model_id": model,
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.5
                }
            }
            
            # Make API request
            response = await self.http_client.post(
                f"/text-to-speech/{voice}",
                json=request_data,
                params={"output_format": format_type}
            )
            
            if response.status_code != 200:
                raise RuntimeError(f"TTS API request failed: {response.status_code} - {response.text}")
            
            # Get audio bytes
            audio_bytes = response.content
            
            self.logger.logger.info(
                "TTS synthesis completed",
                audio_size=len(audio_bytes),
                text_length=len(text)
            )
            
            return audio_bytes
            
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="ELEVENLABS_TTS_ERROR",
                text=text[:100] if text else ""
            )
            raise RuntimeError(f"TTS synthesis failed: {e}")
    
    async def synthesize_and_play(
        self, 
        text: str, 
        voice_id: Optional[str] = None,
        model_id: Optional[str] = None
    ) -> None:
        """
        Convert text to speech and play it immediately.
        
        Args:
            text: Text to convert to speech
            voice_id: Voice ID to use (optional)
            model_id: Model ID to use (optional)
        """
        try:
            audio_bytes = await self.synthesize_speech(
                text=text,
                voice_id=voice_id,
                model_id=model_id
            )
            
            # Play audio
            await self._play_audio_bytes(audio_bytes)
            
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="ELEVENLABS_PLAY_ERROR",
                text=text[:100] if text else ""
            )
            raise RuntimeError(f"Audio playback failed: {e}")
    
    async def synthesize_to_file(
        self, 
        text: str, 
        output_path: Union[str, Path],
        voice_id: Optional[str] = None,
        model_id: Optional[str] = None
    ) -> str:
        """
        Convert text to speech and save to file.
        
        Args:
            text: Text to convert to speech
            output_path: Path to save audio file
            voice_id: Voice ID to use (optional)
            model_id: Model ID to use (optional)
            
        Returns:
            Path to saved audio file
        """
        try:
            audio_bytes = await self.synthesize_speech(
                text=text,
                voice_id=voice_id,
                model_id=model_id
            )
            
            # Ensure output directory exists
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save audio to file
            with open(output_path, 'wb') as f:
                f.write(audio_bytes)
            
            self.logger.logger.info(
                "Audio saved to file",
                output_path=str(output_path),
                file_size=len(audio_bytes)
            )
            
            return str(output_path)
            
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="ELEVENLABS_SAVE_ERROR",
                text=text[:100] if text else "",
                output_path=str(output_path)
            )
            raise RuntimeError(f"Audio save failed: {e}")
    
    async def _play_audio_bytes(self, audio_bytes: bytes) -> None:
        """Play audio bytes using system audio player."""
        try:
            # Save to temporary file and play
            import tempfile
            import subprocess
            import platform
            
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_file_path = temp_file.name
            
            # Play using system audio player
            system = platform.system()
            if system == "Windows":
                subprocess.run(["start", temp_file_path], shell=True)
            elif system == "Darwin":  # macOS
                subprocess.run(["afplay", temp_file_path])
            else:  # Linux
                subprocess.run(["mpv", temp_file_path])
            
            # Clean up temporary file after a delay
            await asyncio.sleep(2)
            os.unlink(temp_file_path)
            
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="AUDIO_PLAYBACK_ERROR"
            )
            raise RuntimeError(f"Audio playback failed: {e}")
    
    async def get_available_voices(self) -> list:
        """Get list of available voices."""
        try:
            response = await self.http_client.get("/voices")
            if response.status_code == 200:
                data = response.json()
                return data.get("voices", [])
            return []
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="VOICES_FETCH_ERROR"
            )
            return []
    
    async def get_voice_by_name(self, name: str) -> Optional[dict]:
        """Get voice by name."""
        try:
            voices = await self.get_available_voices()
            for voice in voices:
                if voice.name.lower() == name.lower():
                    return voice
            return None
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="VOICE_SEARCH_ERROR",
                voice_name=name
            )
            return None
    
    def get_default_voice_id(self) -> str:
        """Get default voice ID."""
        return self.voice_id
    
    def get_default_model_id(self) -> str:
        """Get default model ID."""
        return self.model_id
    
    def get_supported_languages(self) -> list:
        """Get list of supported languages."""
        return ["ko", "en", "ja", "zh", "es", "fr", "de", "it", "pt", "ru"]
    
    async def test_connection(self) -> bool:
        """Test ElevenLabs API connection."""
        try:
            # Try to get voices to test connection
            voices = await self.get_available_voices()
            return len(voices) > 0
        except Exception as e:
            self.logger.log_error(
                error=str(e),
                error_type="CONNECTION_TEST_ERROR"
            )
            return False
    
    async def close(self):
        """Close HTTP client."""
        if self.http_client:
            await self.http_client.aclose()
