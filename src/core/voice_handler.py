"""Voice packet handler for processing audio data."""

import asyncio
from collections import deque
from typing import List, Optional

from ..config import get_settings
from ..config.logging import VoiceBotLogger
from ..models import VoicePacket, VoiceSession
from ..services import STTService, TTSService, AIService, MissionService
from ..utils.audio_utils import AudioProcessor


class VoiceHandler:
    """Voice packet handler for processing audio data."""
    
    def __init__(self):
        """Initialize voice handler."""
        self.settings = get_settings()
        self.logger = VoiceBotLogger("VoiceHandler")
        
        # Services
        self.stt_service = STTService()
        self.tts_service = TTSService()
        self.ai_service = AIService()
        self.mission_service = MissionService()
        
        # Audio processing
        self.audio_processor = AudioProcessor(
            sample_rate=self.settings.audio.sample_rate,
            channels=self.settings.audio.channels
        )
        
        # Voice queues and buffers
        self.voice_queues = {}  # session_id -> deque of packets
        self.silence_timers = {}  # session_id -> last_packet_time
        self.active_sessions = {}  # session_id -> VoiceSession
        
        # Silence detection
        self.silence_threshold = self.settings.audio.silence_threshold
    
    async def process_voice_packet(self, packet: VoicePacket) -> None:
        """Process incoming voice packet."""
        try:
            # Validate packet
            if not packet.audio_data or len(packet.audio_data) == 0:
                self.logger.log_error(
                    session_id=packet.session_id,
                    error="Empty audio data",
                    error_type="EMPTY_AUDIO_DATA"
                )
                return
            
            # Get or create session
            session = await self._get_or_create_session(packet.session_id)
            
            # Add packet to queue
            await self._add_packet_to_queue(session.session_id, packet)
            
            # Update silence timer
            self.silence_timers[session.session_id] = asyncio.get_event_loop().time()
            
            # Check for silence
            if await self._check_silence_detection(session.session_id):
                await self._process_audio_queue(session.session_id)
            
        except Exception as e:
            self.logger.log_error(
                session_id=packet.session_id,
                error=str(e),
                error_type="VOICE_PACKET_PROCESSING_ERROR"
            )
    
    async def _get_or_create_session(self, session_id: str) -> VoiceSession:
        """Get existing session or create new one."""
        if session_id not in self.active_sessions:
            # Create new session
            session = VoiceSession(
                session_id=session_id,
                mission_id="default"  # Will be set by mission service
            )
            self.active_sessions[session_id] = session
            self.voice_queues[session_id] = deque()
            self.silence_timers[session_id] = asyncio.get_event_loop().time()
            
            self.logger.log_session_start(session_id, "default")
        
        return self.active_sessions[session_id]
    
    async def _add_packet_to_queue(self, session_id: str, packet: VoicePacket) -> None:
        """Add packet to voice queue."""
        if session_id in self.voice_queues:
            self.voice_queues[session_id].append(packet)
            
            # Limit queue size
            max_queue_size = 100
            if len(self.voice_queues[session_id]) > max_queue_size:
                self.voice_queues[session_id].popleft()
    
    async def _check_silence_detection(self, session_id: str) -> bool:
        """Check if silence threshold has been reached."""
        if session_id not in self.silence_timers:
            return False
        
        current_time = asyncio.get_event_loop().time()
        last_packet_time = self.silence_timers[session_id]
        
        return (current_time - last_packet_time) >= self.silence_threshold
    
    async def _process_audio_queue(self, session_id: str) -> None:
        """Process audio queue for session."""
        try:
            if session_id not in self.voice_queues:
                return
            
            queue = self.voice_queues[session_id]
            if not queue:
                return
            
            # Get all packets from queue
            packets = list(queue)
            queue.clear()
            
            # Merge audio data
            audio_data = await self._merge_audio_packets(packets)
            
            if not audio_data:
                return
            
            # Process audio through pipeline
            await self._process_audio_pipeline(session_id, audio_data)
            
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="AUDIO_QUEUE_PROCESSING_ERROR"
            )
    
    async def _merge_audio_packets(self, packets: List[VoicePacket]) -> bytes:
        """Merge audio packets into single audio data."""
        try:
            if not packets:
                return b""
            
            # Sort packets by sequence number
            sorted_packets = sorted(packets, key=lambda p: p.sequence_number)
            
            # Merge audio data
            merged_data = b""
            for packet in sorted_packets:
                merged_data += packet.audio_data
            
            return merged_data
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="AUDIO_MERGE_ERROR"
            )
            return b""
    
    async def _process_audio_pipeline(self, session_id: str, audio_data: bytes) -> None:
        """Process audio through STT -> AI -> TTS pipeline."""
        try:
            session = self.active_sessions.get(session_id)
            if not session:
                return
            
            # Step 1: Speech-to-Text
            stt_result = await self.stt_service.transcribe_audio(audio_data)
            if stt_result.is_empty():
                self.logger.logger.debug(
                    "Empty STT result",
                    session_id=session_id,
                    event="empty_stt_result"
                )
                return
            
            # Step 2: AI Processing
            mission = await self.mission_service.get_current_mission()
            if not mission:
                self.logger.log_error(
                    session_id=session_id,
                    error="No active mission",
                    error_type="NO_ACTIVE_MISSION"
                )
                return
            
            ai_response = await self.ai_service.generate_response(stt_result.text, mission)
            
            # Step 3: Text-to-Speech
            if ai_response.text:
                tts_audio = await self.tts_service.synthesize_speech(ai_response.text)
                
                # Send audio response
                await self._send_audio_response(session_id, tts_audio)
            
            # Update session
            session.add_conversation_turn(
                user_input=stt_result.text,
                bot_response=ai_response.text,
                response_type=ai_response.response_type.value,
                processing_time=stt_result.processing_time + ai_response.processing_time
            )
            
            # Check mission completion
            if ai_response.mission_completed:
                session.complete_session()
                await self._handle_mission_completion(session_id, session)
            else:
                # Continue conversation
                await self._handle_conversation_continue(session_id, session, ai_response)
            
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="AUDIO_PIPELINE_ERROR"
            )
    
    async def _send_audio_response(self, session_id: str, audio_data: bytes) -> None:
        """Send audio response back to client."""
        try:
            # Create response packet
            response_packet = VoicePacket(
                session_id=session_id,
                sequence_number=0,  # Will be set by UDP client
                audio_data=audio_data
            )
            
            # TODO: Implement UDP client to send response
            # This would typically involve sending the packet back to the client
            
            self.logger.logger.info(
                "Audio response prepared",
                session_id=session_id,
                size=len(audio_data),
                event="audio_response_prepared"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="AUDIO_RESPONSE_ERROR"
            )
    
    async def _handle_mission_completion(self, session_id: str, session: VoiceSession) -> None:
        """Handle mission completion."""
        try:
            mission = await self.mission_service.get_current_mission()
            if mission:
                success_message = mission.success_message
                
                # Send success message
                tts_audio = await self.tts_service.synthesize_speech(success_message)
                await self._send_audio_response(session_id, tts_audio)
            
            # Log completion
            duration = session.get_session_duration()
            self.logger.log_session_end(session_id, "completed", duration)
            
            # Clean up session
            await self._cleanup_session(session_id)
            
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="MISSION_COMPLETION_ERROR"
            )
    
    async def _handle_conversation_continue(self, session_id: str, session: VoiceSession, ai_response) -> None:
        """Handle conversation continuation."""
        try:
            # Check if response needs clarification
            if ai_response.response_type.value == "UNCLEAR":
                # Send clarification request
                clarification_text = "죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?"
                tts_audio = await self.tts_service.synthesize_speech(clarification_text)
                await self._send_audio_response(session_id, tts_audio)
            
            # Continue conversation
            self.logger.logger.info(
                "Conversation continuing",
                session_id=session_id,
                response_type=ai_response.response_type.value,
                event="conversation_continue"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="CONVERSATION_CONTINUE_ERROR"
            )
    
    async def _cleanup_session(self, session_id: str) -> None:
        """Clean up session resources."""
        try:
            # Remove from active sessions
            if session_id in self.active_sessions:
                del self.active_sessions[session_id]
            
            # Clear voice queue
            if session_id in self.voice_queues:
                del self.voice_queues[session_id]
            
            # Clear silence timer
            if session_id in self.silence_timers:
                del self.silence_timers[session_id]
            
            self.logger.logger.info(
                "Session cleaned up",
                session_id=session_id,
                event="session_cleanup"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id=session_id,
                error=str(e),
                error_type="SESSION_CLEANUP_ERROR"
            )
    
    async def get_active_sessions(self) -> List[VoiceSession]:
        """Get list of active sessions."""
        return list(self.active_sessions.values())
    
    async def get_session_by_id(self, session_id: str) -> Optional[VoiceSession]:
        """Get session by ID."""
        return self.active_sessions.get(session_id)
    
    async def cleanup_expired_sessions(self) -> None:
        """Clean up expired sessions."""
        try:
            current_time = asyncio.get_event_loop().time()
            expired_sessions = []
            
            for session_id, session in self.active_sessions.items():
                if session.get_session_duration() > self.settings.session_timeout:
                    expired_sessions.append(session_id)
            
            for session_id in expired_sessions:
                await self._cleanup_session(session_id)
                self.logger.logger.info(
                    "Expired session cleaned up",
                    session_id=session_id,
                    event="expired_session_cleanup"
                )
                
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="SESSION_CLEANUP_ERROR"
            )
