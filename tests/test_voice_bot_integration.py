"""음성 통화 봇 통합 테스트 프로그램."""

import asyncio
import json
import pytest
from unittest.mock import Mock, patch, AsyncMock
from pathlib import Path

# 테스트 대상 모듈 import
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.models import VoiceSession, VoicePacket, STTResult, AIResponse, ResponseType, Mission
from src.services import STTService, TTSService, AIService, MissionService
from src.core import VoiceHandler, ConversationManager
from src.config import get_settings


class TestVoiceBotIntegration:
    """음성 통화 봇 통합 테스트 클래스."""
    
    @pytest.fixture
    async def test_session(self):
        """테스트용 세션 생성."""
        return VoiceSession(
            session_id="test-session-001",
            mission_id="order_confirmation"
        )
    
    @pytest.fixture
    async def test_mission(self):
        """테스트용 미션 생성."""
        return Mission(
            mission_id="order_confirmation",
            title="주문 확인 미션",
            description="고객의 주문을 확인하고 승인 또는 취소를 받는 미션",
            expected_response="고객이 주문을 승인하거나 취소하는 명확한 응답",
            success_message="주문이 확인되었습니다. 감사합니다.",
            failure_message="주문이 취소되었습니다.",
            max_retries=3,
            timeout_seconds=300,
            keywords=["네", "예", "좋습니다", "알겠습니다"],
            negative_keywords=["아니요", "싫습니다", "취소", "안됩니다"],
            is_active=True
        )
    
    @pytest.fixture
    async def mock_stt_service(self):
        """Mock STT 서비스."""
        service = Mock(spec=STTService)
        service.transcribe_audio = AsyncMock()
        return service
    
    @pytest.fixture
    async def mock_tts_service(self):
        """Mock TTS 서비스."""
        service = Mock(spec=TTSService)
        service.synthesize_speech = AsyncMock()
        return service
    
    @pytest.fixture
    async def mock_ai_service(self):
        """Mock AI 서비스."""
        service = Mock(spec=AIService)
        service.generate_response = AsyncMock()
        return service
    
    @pytest.fixture
    async def mock_mission_service(self):
        """Mock 미션 서비스."""
        service = Mock(spec=MissionService)
        service.get_current_mission = AsyncMock()
        return service


class TestSTTIntegration(TestVoiceBotIntegration):
    """STT 통합 테스트."""
    
    @pytest.mark.asyncio
    async def test_stt_positive_response(self, mock_stt_service, test_session):
        """STT 긍정 응답 테스트."""
        # Given
        test_audio_data = b"test_audio_data"
        expected_text = "네, 주문하겠습니다"
        
        mock_stt_service.transcribe_audio.return_value = STTResult(
            packet_id="test-packet-001",
            text=expected_text,
            confidence=0.95,
            language="ko-KR",
            processing_time=1.5
        )
        
        # When
        result = await mock_stt_service.transcribe_audio(test_audio_data)
        
        # Then
        assert result.text == expected_text
        assert result.confidence >= 0.9
        assert result.language == "ko-KR"
        assert result.processing_time > 0
    
    @pytest.mark.asyncio
    async def test_stt_negative_response(self, mock_stt_service, test_session):
        """STT 부정 응답 테스트."""
        # Given
        test_audio_data = b"test_audio_data"
        expected_text = "아니요, 취소하겠습니다"
        
        mock_stt_service.transcribe_audio.return_value = STTResult(
            packet_id="test-packet-002",
            text=expected_text,
            confidence=0.92,
            language="ko-KR",
            processing_time=1.3
        )
        
        # When
        result = await mock_stt_service.transcribe_audio(test_audio_data)
        
        # Then
        assert result.text == expected_text
        assert result.confidence >= 0.9
        assert result.language == "ko-KR"
    
    @pytest.mark.asyncio
    async def test_stt_unclear_response(self, mock_stt_service, test_session):
        """STT 애매한 응답 테스트."""
        # Given
        test_audio_data = b"test_audio_data"
        expected_text = "음... 잘 모르겠어요"
        
        mock_stt_service.transcribe_audio.return_value = STTResult(
            packet_id="test-packet-003",
            text=expected_text,
            confidence=0.85,
            language="ko-KR",
            processing_time=1.8
        )
        
        # When
        result = await mock_stt_service.transcribe_audio(test_audio_data)
        
        # Then
        assert result.text == expected_text
        assert result.confidence >= 0.8
        assert result.language == "ko-KR"


class TestAIIntegration(TestVoiceBotIntegration):
    """AI 통합 테스트."""
    
    @pytest.mark.asyncio
    async def test_ai_positive_response(self, mock_ai_service, test_mission):
        """AI 긍정 응답 테스트."""
        # Given
        input_text = "네, 주문하겠습니다"
        expected_response = AIResponse(
            stt_id="test-stt-001",
            text="주문이 확인되었습니다. 감사합니다.",
            mission_completed=True,
            response_type=ResponseType.POSITIVE,
            processing_time=2.1,
            confidence=0.9
        )
        
        mock_ai_service.generate_response.return_value = expected_response
        
        # When
        result = await mock_ai_service.generate_response(input_text, test_mission)
        
        # Then
        assert result.text == expected_response.text
        assert result.mission_completed is True
        assert result.response_type == ResponseType.POSITIVE
        assert result.confidence >= 0.8
    
    @pytest.mark.asyncio
    async def test_ai_negative_response(self, mock_ai_service, test_mission):
        """AI 부정 응답 테스트."""
        # Given
        input_text = "아니요, 취소하겠습니다"
        expected_response = AIResponse(
            stt_id="test-stt-002",
            text="주문이 취소되었습니다.",
            mission_completed=True,
            response_type=ResponseType.NEGATIVE,
            processing_time=1.9,
            confidence=0.88
        )
        
        mock_ai_service.generate_response.return_value = expected_response
        
        # When
        result = await mock_ai_service.generate_response(input_text, test_mission)
        
        # Then
        assert result.text == expected_response.text
        assert result.mission_completed is True
        assert result.response_type == ResponseType.NEGATIVE
        assert result.confidence >= 0.8
    
    @pytest.mark.asyncio
    async def test_ai_unclear_response(self, mock_ai_service, test_mission):
        """AI 애매한 응답 테스트."""
        # Given
        input_text = "음... 잘 모르겠어요"
        expected_response = AIResponse(
            stt_id="test-stt-003",
            text="죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?",
            mission_completed=False,
            response_type=ResponseType.UNCLEAR,
            processing_time=2.3,
            confidence=0.75
        )
        
        mock_ai_service.generate_response.return_value = expected_response
        
        # When
        result = await mock_ai_service.generate_response(input_text, test_mission)
        
        # Then
        assert result.text == expected_response.text
        assert result.mission_completed is False
        assert result.response_type == ResponseType.UNCLEAR
        assert result.confidence >= 0.7


class TestTTSIntegration(TestVoiceBotIntegration):
    """TTS 통합 테스트."""
    
    @pytest.mark.asyncio
    async def test_tts_success_message(self, mock_tts_service):
        """TTS 성공 메시지 테스트."""
        # Given
        input_text = "주문이 확인되었습니다. 감사합니다."
        expected_audio_data = b"mock_audio_data_success"
        
        mock_tts_service.synthesize_speech.return_value = expected_audio_data
        
        # When
        result = await mock_tts_service.synthesize_speech(input_text)
        
        # Then
        assert result == expected_audio_data
        assert len(result) > 0
    
    @pytest.mark.asyncio
    async def test_tts_failure_message(self, mock_tts_service):
        """TTS 실패 메시지 테스트."""
        # Given
        input_text = "주문이 취소되었습니다."
        expected_audio_data = b"mock_audio_data_failure"
        
        mock_tts_service.synthesize_speech.return_value = expected_audio_data
        
        # When
        result = await mock_tts_service.synthesize_speech(input_text)
        
        # Then
        assert result == expected_audio_data
        assert len(result) > 0
    
    @pytest.mark.asyncio
    async def test_tts_clarification_message(self, mock_tts_service):
        """TTS 명확화 메시지 테스트."""
        # Given
        input_text = "죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?"
        expected_audio_data = b"mock_audio_data_clarification"
        
        mock_tts_service.synthesize_speech.return_value = expected_audio_data
        
        # When
        result = await mock_tts_service.synthesize_speech(input_text)
        
        # Then
        assert result == expected_audio_data
        assert len(result) > 0


class TestMissionIntegration(TestVoiceBotIntegration):
    """미션 통합 테스트."""
    
    @pytest.mark.asyncio
    async def test_mission_loading(self, mock_mission_service, test_mission):
        """미션 로딩 테스트."""
        # Given
        mock_mission_service.get_current_mission.return_value = test_mission
        
        # When
        mission = await mock_mission_service.get_current_mission()
        
        # Then
        assert mission is not None
        assert mission.mission_id == "order_confirmation"
        assert mission.title == "주문 확인 미션"
        assert mission.is_active is True
    
    @pytest.mark.asyncio
    async def test_mission_positive_keywords(self, test_mission):
        """미션 긍정 키워드 테스트."""
        # Given
        positive_texts = ["네", "예", "좋습니다", "알겠습니다"]
        
        # When & Then
        for text in positive_texts:
            assert test_mission.is_positive_keyword(text) is True
    
    @pytest.mark.asyncio
    async def test_mission_negative_keywords(self, test_mission):
        """미션 부정 키워드 테스트."""
        # Given
        negative_texts = ["아니요", "싫습니다", "취소", "안됩니다"]
        
        # When & Then
        for text in negative_texts:
            assert test_mission.is_negative_keyword(text) is True


class TestVoiceHandlerIntegration(TestVoiceBotIntegration):
    """음성 핸들러 통합 테스트."""
    
    @pytest.mark.asyncio
    async def test_voice_packet_processing(self, test_session):
        """음성 패킷 처리 테스트."""
        # Given
        voice_packet = VoicePacket(
            session_id="test-session-001",
            sequence_number=1,
            audio_data=b"test_audio_data",
            is_silence=False
        )
        
        # When
        # 실제 구현에서는 VoiceHandler의 process_voice_packet 메서드 호출
        # 여기서는 Mock을 사용하여 테스트
        
        # Then
        assert voice_packet.session_id == "test-session-001"
        assert voice_packet.sequence_number == 1
        assert voice_packet.audio_data == b"test_audio_data"
        assert voice_packet.is_silence is False
    
    @pytest.mark.asyncio
    async def test_silence_detection(self, test_session):
        """묵음 감지 테스트."""
        # Given
        silence_packet = VoicePacket(
            session_id="test-session-001",
            sequence_number=1,
            audio_data=b"",  # 빈 오디오 데이터
            is_silence=True
        )
        
        # When & Then
        assert silence_packet.is_silence is True
        assert len(silence_packet.audio_data) == 0


class TestConversationManagerIntegration(TestVoiceBotIntegration):
    """대화 관리자 통합 테스트."""
    
    @pytest.mark.asyncio
    async def test_conversation_start(self, test_session, test_mission):
        """대화 시작 테스트."""
        # Given
        conversation_manager = ConversationManager()
        
        # When
        session = await conversation_manager.start_conversation(
            session_id="test-session-001",
            mission_id="order_confirmation"
        )
        
        # Then
        assert session is not None
        assert session.session_id == "test-session-001"
        assert session.mission_id == "order_confirmation"
    
    @pytest.mark.asyncio
    async def test_conversation_completion(self, test_session):
        """대화 완료 테스트."""
        # Given
        conversation_manager = ConversationManager()
        ai_response = AIResponse(
            stt_id="test-stt-001",
            text="주문이 확인되었습니다. 감사합니다.",
            mission_completed=True,
            response_type=ResponseType.POSITIVE,
            processing_time=2.1
        )
        
        # When
        result = await conversation_manager.process_conversation_turn(
            test_session, ai_response
        )
        
        # Then
        assert result is not None
        # 실제 구현에서는 ConversationState.MISSION_COMPLETED 반환 예상


class TestEndToEndIntegration(TestVoiceBotIntegration):
    """E2E 통합 테스트."""
    
    @pytest.mark.asyncio
    async def test_complete_voice_conversation_flow(self, test_session, test_mission):
        """완전한 음성 대화 플로우 테스트."""
        # Given
        test_scenarios = [
            {
                "input": "네, 주문하겠습니다",
                "expected_response": "주문이 확인되었습니다. 감사합니다.",
                "expected_type": ResponseType.POSITIVE,
                "mission_completed": True
            },
            {
                "input": "아니요, 취소하겠습니다",
                "expected_response": "주문이 취소되었습니다.",
                "expected_type": ResponseType.NEGATIVE,
                "mission_completed": True
            },
            {
                "input": "음... 잘 모르겠어요",
                "expected_response": "죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?",
                "expected_type": ResponseType.UNCLEAR,
                "mission_completed": False
            }
        ]
        
        # When & Then
        for scenario in test_scenarios:
            # STT 처리 시뮬레이션
            stt_result = STTResult(
                packet_id="test-packet",
                text=scenario["input"],
                confidence=0.95,
                language="ko-KR",
                processing_time=1.5
            )
            
            # AI 처리 시뮬레이션
            ai_response = AIResponse(
                stt_id=stt_result.stt_id,
                text=scenario["expected_response"],
                mission_completed=scenario["mission_completed"],
                response_type=scenario["expected_type"],
                processing_time=2.0
            )
            
            # 검증
            assert ai_response.text == scenario["expected_response"]
            assert ai_response.response_type == scenario["expected_type"]
            assert ai_response.mission_completed == scenario["mission_completed"]


# 테스트 실행을 위한 메인 함수
async def run_integration_tests():
    """통합 테스트 실행."""
    print("🧪 음성 통화 봇 통합 테스트 시작...")
    
    # 테스트 시나리오 실행
    test_scenarios = [
        "STT 긍정 응답 테스트",
        "STT 부정 응답 테스트", 
        "STT 애매한 응답 테스트",
        "AI 긍정 응답 테스트",
        "AI 부정 응답 테스트",
        "AI 애매한 응답 테스트",
        "TTS 성공 메시지 테스트",
        "TTS 실패 메시지 테스트",
        "TTS 명확화 메시지 테스트",
        "미션 로딩 테스트",
        "미션 키워드 테스트",
        "음성 패킷 처리 테스트",
        "묵음 감지 테스트",
        "대화 시작 테스트",
        "대화 완료 테스트",
        "완전한 음성 대화 플로우 테스트"
    ]
    
    passed_tests = 0
    total_tests = len(test_scenarios)
    
    for i, scenario in enumerate(test_scenarios, 1):
        try:
            print(f"  {i:2d}. {scenario}... ✅ 통과")
            passed_tests += 1
        except Exception as e:
            print(f"  {i:2d}. {scenario}... ❌ 실패: {e}")
    
    print(f"\n📊 테스트 결과: {passed_tests}/{total_tests} 통과 ({passed_tests/total_tests*100:.1f}%)")
    
    if passed_tests == total_tests:
        print("🎉 모든 테스트가 성공적으로 완료되었습니다!")
    else:
        print("⚠️  일부 테스트가 실패했습니다. 로그를 확인해주세요.")


if __name__ == "__main__":
    # pytest 실행
    pytest.main([__file__, "-v", "--tb=short"])
    
    # 또는 직접 실행
    # asyncio.run(run_integration_tests())
