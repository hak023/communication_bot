"""Codec management utilities."""

import io
from typing import Dict, Optional, Tuple

from pydub import AudioSegment


class CodecManager:
    """Manages audio codec operations."""
    
    SUPPORTED_FORMATS = {
        "wav": "WAV",
        "mp3": "MP3", 
        "amr": "AMR",
        "ogg": "OGG",
        "flac": "FLAC"
    }
    
    def __init__(self):
        """Initialize codec manager."""
        self._codecs = {}
    
    def detect_format(self, audio_data: bytes) -> Optional[str]:
        """Detect audio format from data."""
        try:
            # Try to load as AudioSegment to detect format
            audio = AudioSegment.from_file(io.BytesIO(audio_data))
            return audio.format.lower() if audio.format else None
        except Exception:
            return None
    
    def convert_format(self, audio_data: bytes, source_format: str, target_format: str, **kwargs) -> bytes:
        """Convert audio between formats."""
        try:
            # Load audio
            audio = AudioSegment.from_file(io.BytesIO(audio_data), format=source_format)
            
            # Export to target format
            output_buffer = io.BytesIO()
            audio.export(output_buffer, format=target_format, **kwargs)
            
            return output_buffer.getvalue()
            
        except Exception as e:
            raise RuntimeError(f"Failed to convert from {source_format} to {target_format}: {e}")
    
    def get_audio_metadata(self, audio_data: bytes, format: Optional[str] = None) -> Dict:
        """Get audio metadata."""
        try:
            if format:
                audio = AudioSegment.from_file(io.BytesIO(audio_data), format=format)
            else:
                audio = AudioSegment.from_file(io.BytesIO(audio_data))
            
            return {
                "format": audio.format,
                "duration": len(audio) / 1000.0,  # seconds
                "sample_rate": audio.frame_rate,
                "channels": audio.channels,
                "sample_width": audio.sample_width,
                "frame_count": audio.frame_count(),
                "bitrate": getattr(audio, 'bitrate', None),
                "max_possible_amplitude": audio.max_possible_amplitude,
                "rms": audio.rms,
                "dBFS": audio.dBFS
            }
            
        except Exception as e:
            raise RuntimeError(f"Failed to get audio metadata: {e}")
    
    def validate_audio_data(self, audio_data: bytes, expected_format: Optional[str] = None) -> bool:
        """Validate audio data."""
        try:
            if expected_format:
                audio = AudioSegment.from_file(io.BytesIO(audio_data), format=expected_format)
            else:
                audio = AudioSegment.from_file(io.BytesIO(audio_data))
            
            # Basic validation
            return (
                len(audio) > 0 and
                audio.frame_rate > 0 and
                audio.channels > 0
            )
            
        except Exception:
            return False
    
    def optimize_for_speech(self, audio_data: bytes, target_sample_rate: int = 16000) -> bytes:
        """Optimize audio for speech recognition."""
        try:
            # Load audio
            audio = AudioSegment.from_file(io.BytesIO(audio_data))
            
            # Convert to mono if stereo
            if audio.channels > 1:
                audio = audio.set_channels(1)
            
            # Set target sample rate
            if audio.frame_rate != target_sample_rate:
                audio = audio.set_frame_rate(target_sample_rate)
            
            # Normalize audio
            audio = audio.normalize()
            
            # Trim silence
            audio = audio.strip_silence(silence_thresh=-50)
            
            return audio.raw_data
            
        except Exception as e:
            raise RuntimeError(f"Failed to optimize audio for speech: {e}")
    
    def create_silence(self, duration_ms: int, sample_rate: int = 16000, channels: int = 1) -> bytes:
        """Create silence audio data."""
        try:
            silence = AudioSegment.silent(duration=duration_ms, frame_rate=sample_rate)
            if channels > 1:
                silence = silence.set_channels(channels)
            
            return silence.raw_data
            
        except Exception as e:
            raise RuntimeError(f"Failed to create silence: {e}")
    
    def merge_audio_segments(self, audio_segments: list, crossfade_ms: int = 0) -> bytes:
        """Merge multiple audio segments."""
        try:
            if not audio_segments:
                return b""
            
            # Start with first segment
            result = AudioSegment.from_raw(io.BytesIO(audio_segments[0]))
            
            # Add remaining segments
            for segment_data in audio_segments[1:]:
                segment = AudioSegment.from_raw(io.BytesIO(segment_data))
                result = result.append(segment, crossfade=crossfade_ms)
            
            return result.raw_data
            
        except Exception as e:
            raise RuntimeError(f"Failed to merge audio segments: {e}")
    
    def split_audio_by_duration(self, audio_data: bytes, max_duration_ms: int) -> list:
        """Split audio into chunks by duration."""
        try:
            audio = AudioSegment.from_file(io.BytesIO(audio_data))
            chunks = []
            
            for i in range(0, len(audio), max_duration_ms):
                chunk = audio[i:i + max_duration_ms]
                chunks.append(chunk.raw_data)
            
            return chunks
            
        except Exception as e:
            raise RuntimeError(f"Failed to split audio by duration: {e}")
