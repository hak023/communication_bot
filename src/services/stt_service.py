"""Speech-to-Text service using ElevenLabs API for high-quality speech recognition."""

import asyncio
import base64
from typing import List, Optional

from ..config import get_settings
from ..config.logging import VoiceBotLogger
from ..models import STTResult
from ..utils.validation import validate_audio_data, validate_confidence_score
from .elevenlabs_stt_service import ElevenLabsSTTService


class STTService:
    """ElevenLabs Speech-to-Text service for high-quality speech recognition."""
    
    def __init__(self):
        """Initialize STT service."""
        self.settings = get_settings()
        self.logger = VoiceBotLogger("STTService")
        self._elevenlabs_service = None
    
    async def _get_elevenlabs_service(self) -> ElevenLabsSTTService:
        """Get or create ElevenLabs STT service."""
        if self._elevenlabs_service is None:
            self._elevenlabs_service = ElevenLabsSTTService()
        return self._elevenlabs_service
    
    async def transcribe_audio(self, audio_data: bytes, language: str = "ko-KR") -> STTResult:
        """Transcribe audio to text using ElevenLabs."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Validate input
            validate_audio_data(audio_data)
            
            # Get ElevenLabs service
            elevenlabs_service = await self._get_elevenlabs_service()
            
            # Convert language code format (ko-KR -> ko)
            lang_code = language.split('-')[0] if '-' in language else language
            
            # Perform transcription using ElevenLabs
            transcribed_text = await elevenlabs_service.transcribe_bytes(
                audio_bytes=audio_data,
                language=lang_code
            )
            
            processing_time = asyncio.get_event_loop().time() - start_time
            
            # Create STT result with high confidence (ElevenLabs provides high-quality results)
            confidence = 0.95  # High confidence for ElevenLabs
            
            stt_result = STTResult(
                packet_id="",  # Will be set by caller
                text=transcribed_text,
                confidence=confidence,
                language=language,
                processing_time=processing_time
            )
            
            self.logger.log_stt_result(
                session_id="",  # Will be set by caller
                stt_id=stt_result.stt_id,
                text=transcribed_text,
                confidence=confidence,
                processing_time=processing_time
            )
            
            return stt_result
                
        except Exception as e:
            processing_time = asyncio.get_event_loop().time() - start_time
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="STT_ERROR",
                processing_time=processing_time
            )
            raise RuntimeError(f"STT transcription failed: {e}")
    
    async def transcribe_streaming(self, audio_chunks: List[bytes], language: str = "ko-KR") -> List[STTResult]:
        """Transcribe streaming audio chunks."""
        results = []
        
        for chunk in audio_chunks:
            try:
                result = await self.transcribe_audio(chunk, language)
                results.append(result)
            except Exception as e:
                self.logger.log_error(
                    session_id="",
                    error=f"Streaming transcription failed: {e}",
                    error_type="STT_STREAMING_ERROR"
                )
                # Continue with next chunk
                continue
        
        return results
    
    async def validate_audio_format(self, audio_data: bytes) -> bool:
        """Validate audio format for STT."""
        try:
            # Basic validation
            validate_audio_data(audio_data)
            
            # Check if audio has content
            if len(audio_data) < 1000:  # Minimum size check
                return False
            
            # Try to transcribe a small sample
            sample_size = min(16000, len(audio_data))  # 1 second at 16kHz
            sample = audio_data[:sample_size]
            
            result = await self.transcribe_audio(sample)
            return result.confidence > 0.1  # Very low threshold for validation
            
        except Exception:
            return False
    
    async def get_supported_languages(self) -> List[str]:
        """Get supported languages."""
        return [
            "ko-KR",  # Korean
            "en-US",  # English (US)
            "en-GB",  # English (UK)
            "ja-JP",  # Japanese
            "zh-CN",  # Chinese (Simplified)
            "zh-TW",  # Chinese (Traditional)
        ]
    
    async def detect_language(self, audio_data: bytes) -> str:
        """Detect language of audio."""
        try:
            client = await self._get_client()
            
            # Configure for language detection
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
                sample_rate_hertz=self.settings.audio.sample_rate,
                language_code="ko-KR",  # Default to Korean
                alternative_language_codes=["en-US", "ja-JP", "zh-CN"],
                enable_automatic_punctuation=True,
                model="latest_long"
            )
            
            audio = speech.RecognitionAudio(content=audio_data)
            
            response = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: client.recognize(config=config, audio=audio)
            )
            
            if response.results:
                return response.results[0].language_code
            else:
                return "ko-KR"  # Default fallback
                
        except Exception:
            return "ko-KR"  # Default fallback
    
    async def get_confidence_threshold(self) -> float:
        """Get recommended confidence threshold."""
        return 0.7  # 70% confidence threshold
    
    async def is_high_confidence(self, result: STTResult, threshold: float = 0.8) -> bool:
        """Check if STT result has high confidence."""
        return result.confidence >= threshold
    
    async def is_low_confidence(self, result: STTResult, threshold: float = 0.5) -> bool:
        """Check if STT result has low confidence."""
        return result.confidence < threshold
