"""AI service using OpenAI GPT API."""

import asyncio
import json
from typing import Optional

import httpx
from openai import AsyncOpenAI

from ..config import get_settings
from ..config.logging import VoiceBotLogger
from ..models import AIResponse, ResponseType, Mission
from ..utils.validation import validate_text_input

# 로깅 시스템 import (프론트엔드에서 사용하는 것과 동일)
try:
    from frontend.logging_system import logging_system
except ImportError:
    # 프론트엔드가 아닌 환경에서는 기본 로깅 사용
    logging_system = None


class AIService:
    """OpenAI GPT service for conversation processing."""
    
    def __init__(self):
        """Initialize AI service."""
        self.settings = get_settings()
        self.logger = VoiceBotLogger("AIService")
        self._client = None
    
    async def _get_client(self) -> AsyncOpenAI:
        """Get or create OpenAI client."""
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=self.settings.openai.api_key,
                timeout=self.settings.openai.timeout
            )
        return self._client
    
    async def generate_response(self, text: str, mission: Mission) -> AIResponse:
        """Generate AI response based on text and mission."""
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Validate input
            validate_text_input(text)
            
            # Get client
            client = await self._get_client()
            
            # Create prompt
            prompt = self._create_prompt(text, mission)
            
            # 통합 로깅 시스템에 AI 상호작용 기록
            if logging_system:
                logging_system.log_ai_interaction(
                    prompt=prompt,
                    response="",  # 아직 응답 없음
                    model=self.settings.openai.model
                )
            
            # Call OpenAI API
            response = await client.chat.completions.create(
                model=self.settings.openai.model,
                messages=[
                    {
                        "role": "system",
                        "content": self._get_system_prompt(mission)
                    },
                    {
                        "role": "user", 
                        "content": prompt
                    }
                ],
                max_tokens=self.settings.openai.max_tokens,
                temperature=self.settings.openai.temperature,
                response_format={"type": "json_object"}
            )
            
            processing_time = asyncio.get_event_loop().time() - start_time
            
            # Parse response
            response_text = response.choices[0].message.content
            response_data = json.loads(response_text)
            
            # Create AI response
            ai_response = AIResponse(
                stt_id="",  # Will be set by caller
                text=response_data.get("response", ""),
                mission_completed=response_data.get("mission_completed", False),
                response_type=ResponseType(response_data.get("response_type", "CONTINUE")),
                processing_time=processing_time,
                confidence=response_data.get("confidence", 0.8)
            )
            
            # 통합 로깅 시스템에 최종 AI 응답 기록
            if logging_system:
                logging_system.log_ai_interaction(
                    prompt=prompt,
                    response=ai_response.text,
                    model=self.settings.openai.model
                )
            
            self.logger.log_ai_response(
                session_id="",  # Will be set by caller
                response_id=ai_response.response_id,
                text=ai_response.text,
                response_type=ai_response.response_type.value,
                mission_completed=ai_response.mission_completed,
                processing_time=processing_time
            )
            
            return ai_response
            
        except Exception as e:
            processing_time = asyncio.get_event_loop().time() - start_time
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="AI_ERROR",
                processing_time=processing_time
            )
            
            # Return error response
            return AIResponse(
                stt_id="",
                text="죄송합니다. 처리 중 오류가 발생했습니다.",
                mission_completed=False,
                response_type=ResponseType.CONTINUE,
                processing_time=processing_time,
                error_message=str(e)
            )
    
    def _create_prompt(self, text: str, mission: Mission) -> str:
        """Create prompt for AI."""
        return f"""
사용자 입력: "{text}"

미션 정보:
- 제목: {mission.title}
- 설명: {mission.description}
- 예상 응답: {mission.expected_response}

사용자의 응답을 분석하고 다음 JSON 형식으로 답변해주세요:
{{
    "response": "사용자에게 전달할 응답 메시지",
    "mission_completed": true/false,
    "response_type": "POSITIVE/NEGATIVE/UNCLEAR/CONTINUE",
    "confidence": 0.0-1.0
}}

응답 유형 가이드:
- POSITIVE: 명확한 긍정 응답 (네, 예, 좋습니다, 알겠습니다 등)
- NEGATIVE: 명확한 부정 응답 (아니요, 싫습니다, 취소, 안됩니다 등)  
- UNCLEAR: 애매한 응답 (음..., 잘 모르겠어요, 생각해볼게요 등)
- CONTINUE: 일반적인 대화 계속
"""
    
    def _get_system_prompt(self, mission: Mission) -> str:
        """Get system prompt for AI."""
        return f"""
당신은 음성 통화 봇입니다. 사용자와 자연스러운 대화를 하면서 주어진 미션을 수행해야 합니다.

미션: {mission.title}
설명: {mission.description}

대화 가이드라인:
1. 친근하고 정중한 톤으로 대화하세요
2. 사용자의 응답을 정확히 분석하세요
3. 긍정/부정/애매한 응답을 구분하세요
4. 미션이 완료되면 명확히 표시하세요
5. 한글로 자연스럽게 응답하세요

성공 시 메시지: {mission.success_message}
실패 시 메시지: {mission.failure_message}
"""
    
    async def classify_response(self, text: str) -> ResponseType:
        """Classify user response type."""
        try:
            # Simple keyword-based classification
            text_lower = text.lower()
            
            # Positive keywords
            positive_keywords = ["네", "예", "좋습니다", "알겠습니다", "그렇게", "맞습니다", "동의", "승인"]
            # Negative keywords  
            negative_keywords = ["아니요", "싫습니다", "취소", "안됩니다", "거절", "반대", "싫어"]
            # Unclear keywords
            unclear_keywords = ["음...", "잘 모르겠어요", "생각해볼게요", "잠깐", "잠시만", "어떻게"]
            
            if any(keyword in text_lower for keyword in positive_keywords):
                return ResponseType.POSITIVE
            elif any(keyword in text_lower for keyword in negative_keywords):
                return ResponseType.NEGATIVE
            elif any(keyword in text_lower for keyword in unclear_keywords):
                return ResponseType.UNCLEAR
            else:
                return ResponseType.CONTINUE
                
        except Exception:
            return ResponseType.UNCLEAR
    
    async def check_mission_completion(self, response: AIResponse) -> bool:
        """Check if mission is completed."""
        return response.mission_completed
    
    async def generate_retry_prompt(self, mission: Mission, attempt: int) -> str:
        """Generate retry prompt for unclear responses."""
        if attempt >= mission.max_retries:
            return mission.failure_message
        
        return f"""
{mission.get_retry_message(attempt)}

{mission.description}

다시 한번 확인해주세요.
"""
    
    async def generate_clarification_prompt(self, mission: Mission) -> str:
        """Generate clarification prompt."""
        return f"""
죄송합니다. 명확하지 않은 답변인 것 같습니다.

{mission.description}

네 또는 아니요로 답변해주시면 감사하겠습니다.
"""
    
    async def analyze_conversation_context(self, conversation_history: list, mission: Mission) -> dict:
        """Analyze conversation context."""
        try:
            if not conversation_history:
                return {"context": "initial", "confidence": 0.5}
            
            # Analyze recent turns
            recent_turns = conversation_history[-3:]  # Last 3 turns
            
            positive_count = sum(1 for turn in recent_turns if turn.get("response_type") == "POSITIVE")
            negative_count = sum(1 for turn in recent_turns if turn.get("response_type") == "NEGATIVE")
            unclear_count = sum(1 for turn in recent_turns if turn.get("response_type") == "UNCLEAR")
            
            total_turns = len(recent_turns)
            
            if positive_count > negative_count:
                context = "positive_trend"
                confidence = positive_count / total_turns
            elif negative_count > positive_count:
                context = "negative_trend" 
                confidence = negative_count / total_turns
            elif unclear_count > 0:
                context = "unclear_responses"
                confidence = unclear_count / total_turns
            else:
                context = "neutral"
                confidence = 0.5
            
            return {
                "context": context,
                "confidence": confidence,
                "positive_count": positive_count,
                "negative_count": negative_count,
                "unclear_count": unclear_count,
                "total_turns": total_turns
            }
            
        except Exception:
            return {"context": "unknown", "confidence": 0.0}
    
    async def get_response_suggestions(self, mission: Mission, response_type: ResponseType) -> list:
        """Get response suggestions based on type."""
        suggestions = {
            ResponseType.POSITIVE: [
                mission.success_message,
                "네, 알겠습니다.",
                "그렇게 진행하겠습니다."
            ],
            ResponseType.NEGATIVE: [
                mission.failure_message,
                "네, 취소하겠습니다.",
                "알겠습니다. 진행하지 않겠습니다."
            ],
            ResponseType.UNCLEAR: [
                "죄송합니다. 다시 한번 확인해주세요.",
                "명확하지 않습니다. 다시 말씀해주시겠어요?",
                "네 또는 아니요로 답변해주세요."
            ],
            ResponseType.CONTINUE: [
                "네, 말씀해주세요.",
                "계속 말씀해주세요.",
                "더 자세히 설명해주세요."
            ]
        }
        
        return suggestions.get(response_type, ["네, 말씀해주세요."])
