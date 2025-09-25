"""Conversation manager for handling dialogue flow."""

import asyncio
from typing import Dict, List, Optional

from ..config import get_settings
from ..config.logging import VoiceBotLogger
from ..models import VoiceSession, AIResponse, ConversationState, ConversationResult
from ..services import MissionService, AIService


class ConversationState:
    """Conversation state enumeration."""
    INITIAL = "INITIAL"
    GREETING_RECEIVED = "GREETING_RECEIVED"  # 사용자 "여보세요" 인식됨
    MISSION_PRESENTED = "MISSION_PRESENTED"   # AI 봇이 미션 질문함
    WAITING_FOR_RESPONSE = "WAITING_FOR_RESPONSE"
    PROCESSING_RESPONSE = "PROCESSING_RESPONSE"
    CLARIFICATION_NEEDED = "CLARIFICATION_NEEDED"
    MISSION_COMPLETED = "MISSION_COMPLETED"
    MISSION_FAILED = "MISSION_FAILED"
    TIMEOUT = "TIMEOUT"


class ConversationResult:
    """Conversation result model."""
    
    def __init__(self, success: bool, message: str, session_id: str, duration: float):
        """Initialize conversation result."""
        self.success = success
        self.message = message
        self.session_id = session_id
        self.duration = duration


class ConversationManager:
    """Manages conversation flow and state."""
    
    def __init__(self):
        """Initialize conversation manager."""
        self.settings = get_settings()
        self.logger = VoiceBotLogger("ConversationManager")
        self.mission_service = MissionService()
        self.ai_service = AIService()
        
        # Active conversations
        self.active_conversations: Dict[str, VoiceSession] = {}
        self.conversation_states: Dict[str, ConversationState] = {}
        self.conversation_timeouts: Dict[str, float] = {}
    
    async def start_conversation(self, session_id: str, mission_id: Optional[str] = None) -> VoiceSession:
        """Start new conversation session."""
        try:
            # Load mission
            if mission_id:
                mission = await self.mission_service.get_mission_by_id(mission_id)
            else:
                mission = await self.mission_service.get_current_mission()
            
            if not mission:
                raise ValueError("No mission available")
            
            # Create session
            session = VoiceSession(
                session_id=session_id,
                mission_id=mission.mission_id
            )
            
            # Store session
            self.active_conversations[session_id] = session
            self.conversation_states[session_id] = ConversationState.INITIAL
            self.conversation_timeouts[session_id] = asyncio.get_event_loop().time() + mission.timeout_seconds
            
            self.logger.log_session_start(session_id, mission.mission_id)
            
            return session
            
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="CONVERSATION_START_ERROR"
            )
            raise RuntimeError(f"Failed to start conversation: {e}")
    
    async def handle_greeting(self, session_id: str, greeting_text: str) -> str:
        """Handle user greeting and return bot's initial response."""
        try:
            if session_id not in self.active_conversations:
                raise ValueError("Session not found")
            
            session = self.active_conversations[session_id]
            current_state = self.conversation_states.get(session_id, ConversationState.INITIAL)
            
            # Check if this is a greeting
            if self._is_greeting(greeting_text):
                # Update state
                self.conversation_states[session_id] = ConversationState.GREETING_RECEIVED
                
                # Get mission for initial response
                mission = await self.mission_service.get_mission_by_id(session.mission_id)
                if mission:
                    # Generate initial response
                    initial_response = await self._generate_initial_response(mission)
                    
                    # Add to conversation history
                    session.add_conversation_turn(
                        user_input=greeting_text,
                        bot_response=initial_response,
                        response_type="GREETING",
                        processing_time=0.0
                    )
                    
                    self.logger.logger.info(
                        "Greeting handled",
                        session_id=session_id,
                        greeting=greeting_text,
                        response=initial_response,
                        event="greeting_handled"
                    )
                    
                    return initial_response
                else:
                    raise ValueError("Mission not found")
            else:
                # Not a greeting, process as regular input
                return await self._process_regular_input(session, greeting_text)
                
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="GREETING_HANDLER_ERROR"
            )
            raise RuntimeError(f"Failed to handle greeting: {e}")
    
    async def present_mission(self, session_id: str) -> str:
        """Present mission question to user."""
        try:
            if session_id not in self.active_conversations:
                raise ValueError("Session not found")
            
            session = self.active_conversations[session_id]
            current_state = self.conversation_states.get(session_id, ConversationState.INITIAL)
            
            if current_state != ConversationState.GREETING_RECEIVED:
                raise ValueError("Invalid state for mission presentation")
            
            # Get mission for question
            mission = await self.mission_service.get_mission_by_id(session.mission_id)
            if mission:
                # Generate mission question
                mission_question = await self._generate_mission_question(mission)
                
                # Update state
                self.conversation_states[session_id] = ConversationState.MISSION_PRESENTED
                
                # Add to conversation history
                session.add_conversation_turn(
                    user_input="",
                    bot_response=mission_question,
                    response_type="MISSION_QUESTION",
                    processing_time=0.0
                )
                
                self.logger.logger.info(
                    "Mission presented",
                    session_id=session_id,
                    mission_id=mission.mission_id,
                    question=mission_question,
                    event="mission_presented"
                )
                
                return mission_question
            else:
                raise ValueError("Mission not found")
                
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="MISSION_PRESENTATION_ERROR"
            )
            raise RuntimeError(f"Failed to present mission: {e}")
    
    async def process_conversation_turn(self, session: VoiceSession, response: AIResponse) -> ConversationState:
        """Process conversation turn."""
        try:
            session_id = session.session_id
            current_state = self.conversation_states.get(session_id, ConversationState.INITIAL)
            
            # Update state based on response
            if response.mission_completed:
                new_state = ConversationState.MISSION_COMPLETED
                await self._handle_mission_completion(session, response)
            elif response.response_type.value == "UNCLEAR":
                new_state = ConversationState.CLARIFICATION_NEEDED
                await self._handle_clarification_needed(session, response)
            else:
                new_state = ConversationState.WAITING_FOR_RESPONSE
                await self._handle_response_processing(session, response)
            
            # Update conversation state
            self.conversation_states[session_id] = new_state
            
            self.logger.logger.info(
                "Conversation turn processed",
                session_id=session_id,
                old_state=current_state.value,
                new_state=new_state.value,
                response_type=response.response_type.value,
                event="conversation_turn_processed"
            )
            
            return new_state
            
        except Exception as e:
            self.logger.log_error(
                session_id=session.session_id,
                error=str(e),
                error_type="CONVERSATION_TURN_ERROR"
            )
            return ConversationState.MISSION_FAILED
    
    async def end_conversation(self, session: VoiceSession) -> ConversationResult:
        """End conversation session."""
        try:
            session_id = session.session_id
            duration = session.get_session_duration()
            
            # Determine result
            if session.status.value == "COMPLETED":
                success = True
                message = "Mission completed successfully"
            elif session.status.value == "FAILED":
                success = False
                message = "Mission failed"
            else:
                success = False
                message = "Conversation timeout"
            
            # Create result
            result = ConversationResult(
                success=success,
                message=message,
                session_id=session_id,
                duration=duration
            )
            
            # Clean up
            await self._cleanup_conversation(session_id)
            
            self.logger.log_session_end(session_id, session.status.value, duration)
            
            return result
            
        except Exception as e:
            self.logger.log_error(
                session_id=session.session_id,
                error=str(e),
                error_type="CONVERSATION_END_ERROR"
            )
            return ConversationResult(
                success=False,
                message=f"Error ending conversation: {e}",
                session_id=session.session_id,
                duration=0.0
            )
    
    async def _handle_mission_completion(self, session: VoiceSession, response: AIResponse) -> None:
        """Handle mission completion."""
        try:
            # Mark session as completed
            session.complete_session()
            
            # Get mission for success message
            mission = await self.mission_service.get_mission_by_id(session.mission_id)
            if mission:
                success_message = mission.success_message
                # Add to conversation history
                session.add_conversation_turn(
                    user_input="",
                    bot_response=success_message,
                    response_type="SUCCESS",
                    processing_time=0.0
                )
            
            self.logger.logger.info(
                "Mission completed",
                session_id=session.session_id,
                mission_id=session.mission_id,
                event="mission_completed"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id=session.session_id,
                error=str(e),
                error_type="MISSION_COMPLETION_HANDLER_ERROR"
            )
    
    async def _handle_clarification_needed(self, session: VoiceSession, response: AIResponse) -> None:
        """Handle clarification needed."""
        try:
            # Get mission for clarification message
            mission = await self.mission_service.get_mission_by_id(session.mission_id)
            if mission:
                clarification_text = await self.ai_service.generate_clarification_prompt(mission)
                # Add to conversation history
                session.add_conversation_turn(
                    user_input="",
                    bot_response=clarification_text,
                    response_type="CLARIFICATION",
                    processing_time=0.0
                )
            
            self.logger.logger.info(
                "Clarification needed",
                session_id=session.session_id,
                event="clarification_needed"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id=session.session_id,
                error=str(e),
                error_type="CLARIFICATION_HANDLER_ERROR"
            )
    
    async def _handle_response_processing(self, session: VoiceSession, response: AIResponse) -> None:
        """Handle response processing."""
        try:
            # Add to conversation history
            session.add_conversation_turn(
                user_input="",
                bot_response=response.text,
                response_type=response.response_type.value,
                processing_time=response.processing_time
            )
            
            self.logger.logger.info(
                "Response processed",
                session_id=session.session_id,
                response_type=response.response_type.value,
                event="response_processed"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id=session.session_id,
                error=str(e),
                error_type="RESPONSE_PROCESSING_HANDLER_ERROR"
            )
    
    async def _cleanup_conversation(self, session_id: str) -> None:
        """Clean up conversation resources."""
        try:
            # Remove from active conversations
            if session_id in self.active_conversations:
                del self.active_conversations[session_id]
            
            # Remove conversation state
            if session_id in self.conversation_states:
                del self.conversation_states[session_id]
            
            # Remove timeout
            if session_id in self.conversation_timeouts:
                del self.conversation_timeouts[session_id]
            
            self.logger.logger.info(
                "Conversation cleaned up",
                session_id=session_id,
                event="conversation_cleanup"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="CONVERSATION_CLEANUP_ERROR"
            )
    
    async def get_conversation_state(self, session_id: str) -> Optional[ConversationState]:
        """Get conversation state for session."""
        return self.conversation_states.get(session_id)
    
    async def get_active_conversations(self) -> List[VoiceSession]:
        """Get list of active conversations."""
        return list(self.active_conversations.values())
    
    async def check_timeouts(self) -> List[str]:
        """Check for timed out conversations."""
        try:
            current_time = asyncio.get_event_loop().time()
            timed_out_sessions = []
            
            for session_id, timeout_time in self.conversation_timeouts.items():
                if current_time > timeout_time:
                    timed_out_sessions.append(session_id)
            
            # Handle timed out sessions
            for session_id in timed_out_sessions:
                if session_id in self.active_conversations:
                    session = self.active_conversations[session_id]
                    session.fail_session()
                    
                    # Update state
                    self.conversation_states[session_id] = ConversationState.TIMEOUT
                    
                    self.logger.logger.info(
                        "Conversation timed out",
                        session_id=session_id,
                        event="conversation_timeout"
                    )
            
            return timed_out_sessions
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="TIMEOUT_CHECK_ERROR"
            )
            return []
    
    async def get_conversation_statistics(self) -> dict:
        """Get conversation statistics."""
        try:
            active_count = len(self.active_conversations)
            
            # Count states
            state_counts = {}
            for state in self.conversation_states.values():
                state_counts[state.value] = state_counts.get(state.value, 0) + 1
            
            return {
                "active_conversations": active_count,
                "state_distribution": state_counts,
                "total_timeouts": len(self.conversation_timeouts)
            }
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="CONVERSATION_STATS_ERROR"
            )
            return {}
    
    async def force_end_conversation(self, session_id: str, reason: str = "FORCED_END") -> bool:
        """Force end conversation."""
        try:
            if session_id not in self.active_conversations:
                return False
            
            session = self.active_conversations[session_id]
            session.fail_session()
            
            # Update state
            self.conversation_states[session_id] = ConversationState.MISSION_FAILED
            
            # Clean up
            await self._cleanup_conversation(session_id)
            
            self.logger.logger.info(
                "Conversation force ended",
                session_id=session_id,
                reason=reason,
                event="conversation_force_ended"
            )
            
            return True
            
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="FORCE_END_CONVERSATION_ERROR"
            )
            return False
    
    def _is_greeting(self, text: str) -> bool:
        """Check if text is a greeting."""
        greeting_patterns = [
            "여보세요", "안녕하세요", "안녕", "하이", "hello", "hi"
        ]
        
        text_lower = text.lower().strip()
        for pattern in greeting_patterns:
            if pattern in text_lower:
                return True
        return False
    
    async def _generate_initial_response(self, mission) -> str:
        """Generate initial response after greeting."""
        return f"안녕하세요. {mission.description} 주문을 확인해드리겠습니다."
    
    async def _generate_mission_question(self, mission) -> str:
        """Generate mission question."""
        return f"주문하시겠습니까?"
    
    async def _process_regular_input(self, session: VoiceSession, input_text: str) -> str:
        """Process regular input (not greeting)."""
        # This would integrate with existing AI processing
        # For now, return a simple response
        return "죄송합니다. 다시 말씀해주시겠어요?"
