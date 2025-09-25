"""Voice packet model for UDP communication."""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class VoicePacket(BaseModel):
    """Voice packet model for UDP communication."""
    
    packet_id: str = Field(default_factory=lambda: str(uuid4()))
    session_id: str
    sequence_number: int
    audio_data: bytes
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    is_silence: bool = False
    duration: Optional[float] = None  # audio duration in seconds
    sample_rate: Optional[int] = None  # audio sample rate
    channels: Optional[int] = None  # audio channels
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def get_audio_size(self) -> int:
        """Get audio data size in bytes."""
        return len(self.audio_data)
    
    def is_valid_sequence(self, expected_sequence: int) -> bool:
        """Check if packet sequence is valid."""
        return self.sequence_number == expected_sequence
    
    def get_audio_duration_estimate(self) -> float:
        """Estimate audio duration based on data size and sample rate."""
        if self.duration:
            return self.duration
        
        if self.sample_rate and self.channels:
            # Rough estimation for AMR codec
            bytes_per_second = self.sample_rate * self.channels * 0.1  # AMR is compressed
            return len(self.audio_data) / bytes_per_second
        
        return 0.0
