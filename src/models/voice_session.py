"""Voice session model for managing conversation state."""

from datetime import datetime
from enum import Enum
from typing import List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class SessionStatus(str, Enum):
    """Session status enumeration."""
    ACTIVE = "ACTIVE"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ConversationTurn(BaseModel):
    """Single conversation turn in a session."""
    turn_id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    user_input: str
    bot_response: str
    response_type: str  # POSITIVE, NEGATIVE, UNCLEAR
    processing_time: float  # seconds


class VoiceSession(BaseModel):
    """Voice conversation session model."""
    
    session_id: str = Field(default_factory=lambda: str(uuid4()))
    start_time: datetime = Field(default_factory=datetime.utcnow)
    end_time: Optional[datetime] = None
    status: SessionStatus = SessionStatus.ACTIVE
    mission_id: str
    conversation_history: List[ConversationTurn] = Field(default_factory=list)
    audio_buffer: List[bytes] = Field(default_factory=list)
    
    class Config:
        """Pydantic configuration."""
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def add_conversation_turn(
        self, 
        user_input: str, 
        bot_response: str, 
        response_type: str, 
        processing_time: float
    ) -> None:
        """Add a conversation turn to the session."""
        turn = ConversationTurn(
            user_input=user_input,
            bot_response=bot_response,
            response_type=response_type,
            processing_time=processing_time
        )
        self.conversation_history.append(turn)
    
    def complete_session(self) -> None:
        """Mark session as completed."""
        self.status = SessionStatus.COMPLETED
        self.end_time = datetime.utcnow()
    
    def fail_session(self) -> None:
        """Mark session as failed."""
        self.status = SessionStatus.FAILED
        self.end_time = datetime.utcnow()
    
    def get_session_duration(self) -> float:
        """Get session duration in seconds."""
        end_time = self.end_time or datetime.utcnow()
        return (end_time - self.start_time).total_seconds()
