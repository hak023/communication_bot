"""Mission model for task management."""

from typing import List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field


class Mission(BaseModel):
    """Mission model for task management."""
    
    mission_id: str = Field(default_factory=lambda: str(uuid4()))
    title: str
    description: str
    expected_response: str
    success_message: str = "그렇게 준비해 드리겠습니다."
    failure_message: str = "주문을 취소해 드리겠습니다."
    max_retries: int = Field(default=3, ge=1, le=10)
    timeout_seconds: int = Field(default=300, ge=60, le=1800)  # 5 minutes default
    keywords: List[str] = Field(default_factory=list)
    negative_keywords: List[str] = Field(default_factory=list)
    is_active: bool = True
    # Conversation templates
    greeting_template: str = "안녕하세요. {description} 주문을 확인해드리겠습니다."
    question_template: str = "주문하시겠습니까?"
    clarification_template: str = "죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?"
    
    class Config:
        """Pydantic configuration."""
        json_encoders = {
            str: lambda v: v
        }
    
    def is_positive_keyword(self, text: str) -> bool:
        """Check if text contains positive keywords."""
        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in self.keywords)
    
    def is_negative_keyword(self, text: str) -> bool:
        """Check if text contains negative keywords."""
        text_lower = text.lower()
        return any(keyword.lower() in text_lower for keyword in self.negative_keywords)
    
    def get_retry_message(self, attempt: int) -> str:
        """Get retry message for attempt number."""
        if attempt >= self.max_retries:
            return f"최대 재시도 횟수({self.max_retries})를 초과했습니다. {self.failure_message}"
        return f"다시 한번 확인해주세요. ({attempt}/{self.max_retries})"
    
    def is_timeout(self, elapsed_seconds: float) -> bool:
        """Check if mission has timed out."""
        return elapsed_seconds > self.timeout_seconds
    
    def get_remaining_retries(self, current_attempt: int) -> int:
        """Get remaining retry attempts."""
        return max(0, self.max_retries - current_attempt)
    
    def validate_mission(self) -> List[str]:
        """Validate mission configuration and return errors."""
        errors = []
        
        if not self.title.strip():
            errors.append("Mission title cannot be empty")
        
        if not self.description.strip():
            errors.append("Mission description cannot be empty")
        
        if not self.expected_response.strip():
            errors.append("Expected response cannot be empty")
        
        if self.max_retries < 1:
            errors.append("Max retries must be at least 1")
        
        if self.timeout_seconds < 60:
            errors.append("Timeout must be at least 60 seconds")
        
        return errors
