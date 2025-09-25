"""AI response model for GPT interactions."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class ResponseType(str, Enum):
    """Response type enumeration."""
    POSITIVE = "POSITIVE"
    NEGATIVE = "NEGATIVE"
    UNCLEAR = "UNCLEAR"
    CONTINUE = "CONTINUE"


class AIResponse(BaseModel):
    """AI response model from OpenAI GPT."""
    
    response_id: str = Field(default_factory=lambda: str(uuid4()))
    stt_id: str
    text: str
    mission_completed: bool = False
    response_type: ResponseType = ResponseType.CONTINUE
    processing_time: float = Field(ge=0.0, description="Processing time in seconds")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    retry_count: int = 0
    error_message: Optional[str] = None
    
    class Config:
        """Pydantic configuration."""
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def is_positive_response(self) -> bool:
        """Check if response is positive."""
        return self.response_type == ResponseType.POSITIVE
    
    def is_negative_response(self) -> bool:
        """Check if response is negative."""
        return self.response_type == ResponseType.NEGATIVE
    
    def is_unclear_response(self) -> bool:
        """Check if response is unclear."""
        return self.response_type == ResponseType.UNCLEAR
    
    def should_retry(self, max_retries: int = 3) -> bool:
        """Check if response should be retried."""
        return self.retry_count < max_retries and not self.mission_completed
    
    def increment_retry(self) -> None:
        """Increment retry count."""
        self.retry_count += 1
    
    def get_response_speed(self) -> float:
        """Get response generation speed (characters per second)."""
        if self.processing_time <= 0:
            return 0.0
        return len(self.text) / self.processing_time
    
    def is_successful(self) -> bool:
        """Check if response is successful."""
        return self.error_message is None and self.text.strip() != ""
