"""STT (Speech-to-Text) result model."""

from datetime import datetime
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class STTResult(BaseModel):
    """Speech-to-Text result model."""
    
    stt_id: str = Field(default_factory=lambda: str(uuid4()))
    packet_id: str
    text: str
    confidence: float = Field(ge=0.0, le=1.0, description="Confidence score between 0.0 and 1.0")
    language: str = "ko-KR"
    processing_time: float = Field(ge=0.0, description="Processing time in seconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    word_count: Optional[int] = None
    is_final: bool = True
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def is_high_confidence(self, threshold: float = 0.8) -> bool:
        """Check if STT result has high confidence."""
        return self.confidence >= threshold
    
    def is_low_confidence(self, threshold: float = 0.5) -> bool:
        """Check if STT result has low confidence."""
        return self.confidence < threshold
    
    def get_word_count(self) -> int:
        """Get word count from text."""
        if self.word_count is not None:
            return self.word_count
        return len(self.text.split())
    
    def is_empty(self) -> bool:
        """Check if text is empty or whitespace only."""
        return not self.text or not self.text.strip()
    
    def get_processing_speed(self) -> float:
        """Get processing speed (words per second)."""
        if self.processing_time <= 0:
            return 0.0
        return self.get_word_count() / self.processing_time
