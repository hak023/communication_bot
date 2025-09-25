"""Audio processing utilities."""

import io
import wave
from typing import Optional, Tuple

import numpy as np
from pydub import AudioSegment
from pydub.utils import which


class AMRCodec:
    """AMR codec utilities for audio compression."""
    
    def __init__(self, bitrate: int = 12200):
        """Initialize AMR codec with specified bitrate."""
        self.bitrate = bitrate
        self.ffmpeg_path = which("ffmpeg")
        if not self.ffmpeg_path:
            raise RuntimeError("ffmpeg not found. Please install ffmpeg.")
    
    def encode_to_amr(self, audio_data: bytes, sample_rate: int = 16000) -> bytes:
        """Encode audio data to AMR format."""
        try:
            # Convert bytes to AudioSegment
            audio = AudioSegment.from_raw(
                io.BytesIO(audio_data),
                sample_width=2,  # 16-bit
                frame_rate=sample_rate,
                channels=1
            )
            
            # Export to AMR format
            amr_buffer = io.BytesIO()
            audio.export(amr_buffer, format="amr", bitrate=f"{self.bitrate}")
            return amr_buffer.getvalue()
            
        except Exception as e:
            raise RuntimeError(f"Failed to encode audio to AMR: {e}")
    
    def decode_from_amr(self, amr_data: bytes) -> Tuple[bytes, int]:
        """Decode AMR data to raw audio."""
        try:
            # Load AMR data
            audio = AudioSegment.from_file(io.BytesIO(amr_data), format="amr")
            
            # Convert to raw audio
            raw_audio = audio.raw_data
            sample_rate = audio.frame_rate
            
            return raw_audio, sample_rate
            
        except Exception as e:
            raise RuntimeError(f"Failed to decode AMR audio: {e}")
    
    def get_amr_duration(self, amr_data: bytes) -> float:
        """Get duration of AMR audio in seconds."""
        try:
            audio = AudioSegment.from_file(io.BytesIO(amr_data), format="amr")
            return len(audio) / 1000.0  # Convert milliseconds to seconds
        except Exception:
            return 0.0


class AudioProcessor:
    """Audio processing utilities."""
    
    def __init__(self, sample_rate: int = 16000, channels: int = 1):
        """Initialize audio processor."""
        self.sample_rate = sample_rate
        self.channels = channels
    
    def detect_silence(self, audio_data: bytes, threshold: float = 0.01, min_silence_duration: float = 0.5) -> bool:
        """Detect if audio contains silence."""
        try:
            # Convert bytes to numpy array
            audio_array = np.frombuffer(audio_data, dtype=np.int16)
            
            # Calculate RMS (Root Mean Square) for volume detection
            rms = np.sqrt(np.mean(audio_array**2))
            
            # Check if audio is below threshold
            return rms < threshold
            
        except Exception:
            return True  # Assume silence if processing fails
    
    def normalize_audio(self, audio_data: bytes) -> bytes:
        """Normalize audio data."""
        try:
            # Convert to AudioSegment
            audio = AudioSegment.from_raw(
                io.BytesIO(audio_data),
                sample_width=2,
                frame_rate=self.sample_rate,
                channels=self.channels
            )
            
            # Normalize audio
            normalized = audio.normalize()
            
            # Convert back to bytes
            return normalized.raw_data
            
        except Exception as e:
            raise RuntimeError(f"Failed to normalize audio: {e}")
    
    def trim_silence(self, audio_data: bytes, silence_threshold: int = -50) -> bytes:
        """Trim silence from beginning and end of audio."""
        try:
            # Convert to AudioSegment
            audio = AudioSegment.from_raw(
                io.BytesIO(audio_data),
                sample_width=2,
                frame_rate=self.sample_rate,
                channels=self.channels
            )
            
            # Trim silence
            trimmed = audio.strip_silence(silence_thresh=silence_threshold)
            
            # Convert back to bytes
            return trimmed.raw_data
            
        except Exception as e:
            raise RuntimeError(f"Failed to trim silence: {e}")
    
    def get_audio_info(self, audio_data: bytes) -> dict:
        """Get audio information."""
        try:
            audio = AudioSegment.from_raw(
                io.BytesIO(audio_data),
                sample_width=2,
                frame_rate=self.sample_rate,
                channels=self.channels
            )
            
            return {
                "duration": len(audio) / 1000.0,  # seconds
                "sample_rate": audio.frame_rate,
                "channels": audio.channels,
                "sample_width": audio.sample_width,
                "frame_count": audio.frame_count(),
                "max_possible_amplitude": audio.max_possible_amplitude,
                "rms": audio.rms,
                "dBFS": audio.dBFS
            }
            
        except Exception as e:
            raise RuntimeError(f"Failed to get audio info: {e}")
    
    def convert_sample_rate(self, audio_data: bytes, target_sample_rate: int) -> bytes:
        """Convert audio to target sample rate."""
        try:
            audio = AudioSegment.from_raw(
                io.BytesIO(audio_data),
                sample_width=2,
                frame_rate=self.sample_rate,
                channels=self.channels
            )
            
            # Convert sample rate
            converted = audio.set_frame_rate(target_sample_rate)
            
            return converted.raw_data
            
        except Exception as e:
            raise RuntimeError(f"Failed to convert sample rate: {e}")
    
    def split_audio_by_silence(self, audio_data: bytes, silence_threshold: int = -50, min_silence_len: int = 1000) -> list:
        """Split audio by silence detection."""
        try:
            audio = AudioSegment.from_raw(
                io.BytesIO(audio_data),
                sample_width=2,
                frame_rate=self.sample_rate,
                channels=self.channels
            )
            
            # Split by silence
            chunks = audio.split_to_mono()[0].split_on_silence(
                silence_thresh=silence_threshold,
                min_silence_len=min_silence_len
            )
            
            return [chunk.raw_data for chunk in chunks]
            
        except Exception as e:
            raise RuntimeError(f"Failed to split audio by silence: {e}")
