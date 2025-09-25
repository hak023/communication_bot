"""Text-to-Speech service using ElevenLabs API for high-quality speech synthesis."""

import asyncio
from typing import List, Optional

from ..config import get_settings
from ..config.logging import VoiceBotLogger
from ..utils.validation import validate_text_input
from .elevenlabs_tts_service import ElevenLabsTTSService


class Voice:
    """Voice configuration for TTS."""
    
    def __init__(self, name: str, language_code: str, gender: str = "NEUTRAL"):
        """Initialize voice configuration."""
        self.name = name
        self.language_code = language_code
        self.gender = gender


class TTSService:
    """ElevenLabs Text-to-Speech service for high-quality speech synthesis."""
    
    def __init__(self):
        """Initialize TTS service."""
        self.settings = get_settings()
        self.logger = VoiceBotLogger("TTSService")
        self._elevenlabs_service = None
    
    async def _get_elevenlabs_service(self) -> ElevenLabsTTSService:
        """Get or create ElevenLabs TTS service."""
        if self._elevenlabs_service is None:
            self._elevenlabs_service = ElevenLabsTTSService()
        return self._elevenlabs_service
    
    async def synthesize_speech(self, text: str, voice: Optional[Voice] = None) -> bytes:
        """Synthesize text to speech using ElevenLabs."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Validate input
            validate_text_input(text)
            
            # Get ElevenLabs service
            elevenlabs_service = await self._get_elevenlabs_service()
            
            # Use voice ID if provided, otherwise use default
            voice_id = None
            if voice and hasattr(voice, 'name'):
                voice_id = voice.name  # Use voice name as voice_id
            
            # Perform synthesis using ElevenLabs
            audio_bytes = await elevenlabs_service.synthesize_speech(
                text=text,
                voice_id=voice_id
            )
            
            # Log performance
            processing_time = asyncio.get_event_loop().time() - start_time
            self.logger.log_tts_result(
                session_id="",  # Will be set by caller
                text=text,
                audio_size=len(audio_bytes),
                processing_time=processing_time
            )
            
            return audio_bytes
            
        except Exception as e:
            processing_time = asyncio.get_event_loop().time() - start_time
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="TTS_ERROR",
                processing_time=processing_time
            )
            raise RuntimeError(f"TTS synthesis failed: {e}")
    
    async def synthesize_ssml(self, ssml: str, voice: Optional[Voice] = None) -> bytes:
        """Synthesize SSML to speech."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Validate input
            validate_text_input(ssml)
            
            # Get client
            client = await self._get_client()
            
            # Configure voice
            if voice is None:
                voice = Voice(
                    name=self.settings.google_cloud.tts_voice,
                    language_code=self.settings.google_cloud.tts_language
                )
            
            # Configure synthesis input
            synthesis_input = texttospeech.SynthesisInput(ssml=ssml)
            
            # Configure voice parameters
            voice_config = texttospeech.VoiceSelectionParams(
                language_code=voice.language_code,
                name=voice.name,
                ssml_gender=getattr(texttospeech.SsmlVoiceGender, voice.gender)
            )
            
            # Configure audio encoding
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.AMR,
                sample_rate_hertz=self.settings.audio.sample_rate,
                speaking_rate=1.0,
                pitch=0.0,
                volume_gain_db=0.0
            )
            
            # Perform synthesis
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: client.synthesize_speech(
                    input=synthesis_input,
                    voice=voice_config,
                    audio_config=audio_config
                )
            )
            
            processing_time = asyncio.get_event_loop().time() - start_time
            audio_data = response.audio_content
            
            self.logger.log_tts_result(
                session_id="",
                text=ssml,
                audio_size=len(audio_data),
                processing_time=processing_time
            )
            
            return audio_data
            
        except Exception as e:
            processing_time = asyncio.get_event_loop().time() - start_time
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="TTS_SSML_ERROR",
                processing_time=processing_time
            )
            raise RuntimeError(f"TTS SSML synthesis failed: {e}")
    
    async def get_available_voices(self, language_code: str = "ko-KR") -> List[Voice]:
        """Get available voices for language."""
        try:
            client = await self._get_client()
            
            # Get voices
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: client.list_voices(language_code=language_code)
            )
            
            voices = []
            for voice in response.voices:
                voices.append(Voice(
                    name=voice.name,
                    language_code=voice.language_codes[0],
                    gender=voice.ssml_gender.name
                ))
            
            return voices
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="TTS_VOICE_LIST_ERROR"
            )
            # Return default voices
            return [
                Voice("ko-KR-Wavenet-A", "ko-KR", "FEMALE"),
                Voice("ko-KR-Wavenet-B", "ko-KR", "MALE"),
                Voice("ko-KR-Wavenet-C", "ko-KR", "FEMALE"),
                Voice("ko-KR-Wavenet-D", "ko-KR", "MALE"),
            ]
    
    async def configure_voice_settings(self, voice: Voice, speaking_rate: float = 1.0, pitch: float = 0.0, volume_gain_db: float = 0.0) -> dict:
        """Configure voice settings."""
        return {
            "voice": voice,
            "speaking_rate": speaking_rate,
            "pitch": pitch,
            "volume_gain_db": volume_gain_db
        }
    
    async def create_ssml(self, text: str, speaking_rate: float = 1.0, pitch: float = 0.0, volume_gain_db: float = 0.0) -> str:
        """Create SSML from text with voice settings."""
        ssml = f"""
        <speak>
            <prosody rate="{speaking_rate}" pitch="{pitch:+}%" volume="{volume_gain_db:+}dB">
                {text}
            </prosody>
        </speak>
        """
        return ssml.strip()
    
    async def synthesize_with_emotion(self, text: str, emotion: str = "neutral") -> bytes:
        """Synthesize text with emotional tone."""
        try:
            # Map emotions to SSML parameters
            emotion_settings = {
                "happy": {"rate": 1.1, "pitch": 5, "volume": 2},
                "sad": {"rate": 0.9, "pitch": -5, "volume": -2},
                "angry": {"rate": 1.2, "pitch": 10, "volume": 5},
                "calm": {"rate": 0.8, "pitch": -3, "volume": -1},
                "neutral": {"rate": 1.0, "pitch": 0, "volume": 0}
            }
            
            settings = emotion_settings.get(emotion, emotion_settings["neutral"])
            
            # Create SSML with emotion
            ssml = await self.create_ssml(
                text=text,
                speaking_rate=settings["rate"],
                pitch=settings["pitch"],
                volume_gain_db=settings["volume"]
            )
            
            return await self.synthesize_ssml(ssml)
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="TTS_EMOTION_ERROR"
            )
            # Fallback to normal synthesis
            return await self.synthesize_speech(text)
    
    async def get_audio_duration(self, audio_data: bytes) -> float:
        """Get estimated audio duration."""
        try:
            # Rough estimation for AMR audio
            # AMR typically has bitrate around 12.2 kbps
            bitrate = 12200  # bits per second
            duration = (len(audio_data) * 8) / bitrate
            return duration
        except Exception:
            return 0.0
    
    async def validate_audio_output(self, audio_data: bytes) -> bool:
        """Validate synthesized audio output."""
        try:
            # Basic validation
            if not audio_data or len(audio_data) == 0:
                return False
            
            # Check minimum size (very short audio)
            if len(audio_data) < 100:
                return False
            
            return True
            
        except Exception:
            return False
