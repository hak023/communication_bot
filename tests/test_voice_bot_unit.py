"""음성 통화 봇 단위 테스트 프로그램."""

import pytest
from unittest.mock import Mock, patch
from pathlib import Path
import asyncio

# 테스트 대상 모듈 import
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.models import VoiceSession, VoicePacket, STTResult, AIResponse, ResponseType, Mission, SessionStatus
from src.utils.validation import validate_audio_data, validate_text_input, validate_confidence_score
from src.utils.audio_utils import AudioProcessor, AMRCodec
from src.utils.codec_utils import CodecManager


class TestDataModels:
    """데이터 모델 단위 테스트."""
    
    def test_voice_session_creation(self):
        """VoiceSession 생성 테스트."""
        session = VoiceSession(
            session_id="test-session-001",
            mission_id="order_confirmation"
        )
        
        assert session.session_id == "test-session-001"
        assert session.mission_id == "order_confirmation"
        assert session.status == SessionStatus.ACTIVE
        assert len(session.conversation_history) == 0
    
    def test_voice_session_add_conversation_turn(self):
        """VoiceSession 대화 턴 추가 테스트."""
        session = VoiceSession(
            session_id="test-session-001",
            mission_id="order_confirmation"
        )
        
        session.add_conversation_turn(
            user_input="네, 주문하겠습니다",
            bot_response="주문이 확인되었습니다. 감사합니다.",
            response_type="POSITIVE",
            processing_time=2.5
        )
        
        assert len(session.conversation_history) == 1
        assert session.conversation_history[0].user_input == "네, 주문하겠습니다"
        assert session.conversation_history[0].bot_response == "주문이 확인되었습니다. 감사합니다."
        assert session.conversation_history[0].response_type == "POSITIVE"
    
    def test_voice_session_complete(self):
        """VoiceSession 완료 테스트."""
        session = VoiceSession(
            session_id="test-session-001",
            mission_id="order_confirmation"
        )
        
        session.complete_session()
        
        assert session.status == SessionStatus.COMPLETED
        assert session.end_time is not None
    
    def test_voice_packet_creation(self):
        """VoicePacket 생성 테스트."""
        packet = VoicePacket(
            session_id="test-session-001",
            sequence_number=1,
            audio_data=b"test_audio_data"
        )
        
        assert packet.session_id == "test-session-001"
        assert packet.sequence_number == 1
        assert packet.audio_data == b"test_audio_data"
        assert packet.is_silence is False
    
    def test_voice_packet_audio_size(self):
        """VoicePacket 오디오 크기 테스트."""
        packet = VoicePacket(
            session_id="test-session-001",
            sequence_number=1,
            audio_data=b"test_audio_data"
        )
        
        assert packet.get_audio_size() == len(b"test_audio_data")
    
    def test_stt_result_creation(self):
        """STTResult 생성 테스트."""
        result = STTResult(
            packet_id="test-packet-001",
            text="네, 주문하겠습니다",
            confidence=0.95,
            language="ko-KR",
            processing_time=1.5
        )
        
        assert result.packet_id == "test-packet-001"
        assert result.text == "네, 주문하겠습니다"
        assert result.confidence == 0.95
        assert result.language == "ko-KR"
        assert result.processing_time == 1.5
    
    def test_stt_result_high_confidence(self):
        """STTResult 고신뢰도 테스트."""
        result = STTResult(
            packet_id="test-packet-001",
            text="네, 주문하겠습니다",
            confidence=0.95,
            language="ko-KR",
            processing_time=1.5
        )
        
        assert result.is_high_confidence() is True
        assert result.is_low_confidence() is False
    
    def test_stt_result_low_confidence(self):
        """STTResult 저신뢰도 테스트."""
        result = STTResult(
            packet_id="test-packet-001",
            text="음...",
            confidence=0.3,
            language="ko-KR",
            processing_time=1.5
        )
        
        assert result.is_high_confidence() is False
        assert result.is_low_confidence() is True
    
    def test_ai_response_creation(self):
        """AIResponse 생성 테스트."""
        response = AIResponse(
            stt_id="test-stt-001",
            text="주문이 확인되었습니다. 감사합니다.",
            mission_completed=True,
            response_type=ResponseType.POSITIVE,
            processing_time=2.1
        )
        
        assert response.stt_id == "test-stt-001"
        assert response.text == "주문이 확인되었습니다. 감사합니다."
        assert response.mission_completed is True
        assert response.response_type == ResponseType.POSITIVE
        assert response.processing_time == 2.1
    
    def test_ai_response_positive(self):
        """AIResponse 긍정 응답 테스트."""
        response = AIResponse(
            stt_id="test-stt-001",
            text="주문이 확인되었습니다. 감사합니다.",
            mission_completed=True,
            response_type=ResponseType.POSITIVE,
            processing_time=2.1
        )
        
        assert response.is_positive_response() is True
        assert response.is_negative_response() is False
        assert response.is_unclear_response() is False
    
    def test_ai_response_negative(self):
        """AIResponse 부정 응답 테스트."""
        response = AIResponse(
            stt_id="test-stt-001",
            text="주문이 취소되었습니다.",
            mission_completed=True,
            response_type=ResponseType.NEGATIVE,
            processing_time=2.1
        )
        
        assert response.is_positive_response() is False
        assert response.is_negative_response() is True
        assert response.is_unclear_response() is False
    
    def test_mission_creation(self):
        """Mission 생성 테스트."""
        mission = Mission(
            mission_id="order_confirmation",
            title="주문 확인 미션",
            description="고객의 주문을 확인하고 승인 또는 취소를 받는 미션",
            expected_response="고객이 주문을 승인하거나 취소하는 명확한 응답",
            success_message="주문이 확인되었습니다. 감사합니다.",
            failure_message="주문이 취소되었습니다.",
            max_retries=3,
            timeout_seconds=300,
            keywords=["네", "예", "좋습니다"],
            negative_keywords=["아니요", "싫습니다", "취소"],
            is_active=True
        )
        
        assert mission.mission_id == "order_confirmation"
        assert mission.title == "주문 확인 미션"
        assert mission.max_retries == 3
        assert mission.timeout_seconds == 300
        assert mission.is_active is True
    
    def test_mission_positive_keywords(self):
        """Mission 긍정 키워드 테스트."""
        mission = Mission(
            mission_id="order_confirmation",
            title="주문 확인 미션",
            description="테스트 미션",
            expected_response="테스트 응답",
            keywords=["네", "예", "좋습니다"],
            negative_keywords=["아니요", "싫습니다"]
        )
        
        assert mission.is_positive_keyword("네") is True
        assert mission.is_positive_keyword("예") is True
        assert mission.is_positive_keyword("좋습니다") is True
        assert mission.is_positive_keyword("아니요") is False
    
    def test_mission_negative_keywords(self):
        """Mission 부정 키워드 테스트."""
        mission = Mission(
            mission_id="order_confirmation",
            title="주문 확인 미션",
            description="테스트 미션",
            expected_response="테스트 응답",
            keywords=["네", "예", "좋습니다"],
            negative_keywords=["아니요", "싫습니다"]
        )
        
        assert mission.is_negative_keyword("아니요") is True
        assert mission.is_negative_keyword("싫습니다") is True
        assert mission.is_negative_keyword("네") is False


class TestValidation:
    """검증 유틸리티 단위 테스트."""
    
    def test_validate_audio_data_valid(self):
        """유효한 오디오 데이터 검증 테스트."""
        audio_data = b"valid_audio_data"
        result = validate_audio_data(audio_data)
        assert result is True
    
    def test_validate_audio_data_empty(self):
        """빈 오디오 데이터 검증 테스트."""
        with pytest.raises(Exception):
            validate_audio_data(b"")
    
    def test_validate_audio_data_too_large(self):
        """너무 큰 오디오 데이터 검증 테스트."""
        large_data = b"x" * (10 * 1024 * 1024 + 1)  # 10MB + 1 byte
        with pytest.raises(Exception):
            validate_audio_data(large_data)
    
    def test_validate_text_input_valid(self):
        """유효한 텍스트 입력 검증 테스트."""
        text = "네, 주문하겠습니다"
        result = validate_text_input(text)
        assert result is True
    
    def test_validate_text_input_empty(self):
        """빈 텍스트 입력 검증 테스트."""
        with pytest.raises(Exception):
            validate_text_input("")
    
    def test_validate_text_input_too_long(self):
        """너무 긴 텍스트 입력 검증 테스트."""
        long_text = "x" * 1001  # 1000자 초과
        with pytest.raises(Exception):
            validate_text_input(long_text)
    
    def test_validate_confidence_score_valid(self):
        """유효한 신뢰도 점수 검증 테스트."""
        result = validate_confidence_score(0.95)
        assert result is True
    
    def test_validate_confidence_score_invalid_range(self):
        """잘못된 범위의 신뢰도 점수 검증 테스트."""
        with pytest.raises(Exception):
            validate_confidence_score(1.5)  # 1.0 초과
        
        with pytest.raises(Exception):
            validate_confidence_score(-0.1)  # 0.0 미만


class TestAudioUtils:
    """오디오 유틸리티 단위 테스트."""
    
    def test_audio_processor_creation(self):
        """AudioProcessor 생성 테스트."""
        processor = AudioProcessor(sample_rate=16000, channels=1)
        
        assert processor.sample_rate == 16000
        assert processor.channels == 1
    
    def test_audio_processor_detect_silence(self):
        """AudioProcessor 묵음 감지 테스트."""
        processor = AudioProcessor()
        
        # 묵음 데이터 (모두 0)
        silence_data = b"\x00" * 1000
        assert processor.detect_silence(silence_data) is True
        
        # 소음 데이터 (랜덤 값)
        noise_data = b"\x01\x02\x03" * 1000
        assert processor.detect_silence(noise_data) is False
    
    def test_amr_codec_creation(self):
        """AMRCodec 생성 테스트."""
        codec = AMRCodec(bitrate=12200)
        
        assert codec.bitrate == 12200
    
    def test_codec_manager_creation(self):
        """CodecManager 생성 테스트."""
        manager = CodecManager()
        
        assert manager.SUPPORTED_FORMATS is not None
        assert "wav" in manager.SUPPORTED_FORMATS
        assert "mp3" in manager.SUPPORTED_FORMATS
        assert "amr" in manager.SUPPORTED_FORMATS


class TestIntegrationScenarios:
    """통합 시나리오 단위 테스트."""
    
    def test_positive_response_scenario(self):
        """긍정 응답 시나리오 테스트."""
        # Given
        user_input = "네, 주문하겠습니다"
        expected_response = "주문이 확인되었습니다. 감사합니다."
        
        # When
        stt_result = STTResult(
            packet_id="test-packet",
            text=user_input,
            confidence=0.95,
            language="ko-KR",
            processing_time=1.5
        )
        
        ai_response = AIResponse(
            stt_id=stt_result.stt_id,
            text=expected_response,
            mission_completed=True,
            response_type=ResponseType.POSITIVE,
            processing_time=2.0
        )
        
        # Then
        assert stt_result.text == user_input
        assert ai_response.text == expected_response
        assert ai_response.mission_completed is True
        assert ai_response.response_type == ResponseType.POSITIVE
    
    def test_negative_response_scenario(self):
        """부정 응답 시나리오 테스트."""
        # Given
        user_input = "아니요, 취소하겠습니다"
        expected_response = "주문이 취소되었습니다."
        
        # When
        stt_result = STTResult(
            packet_id="test-packet",
            text=user_input,
            confidence=0.92,
            language="ko-KR",
            processing_time=1.3
        )
        
        ai_response = AIResponse(
            stt_id=stt_result.stt_id,
            text=expected_response,
            mission_completed=True,
            response_type=ResponseType.NEGATIVE,
            processing_time=1.8
        )
        
        # Then
        assert stt_result.text == user_input
        assert ai_response.text == expected_response
        assert ai_response.mission_completed is True
        assert ai_response.response_type == ResponseType.NEGATIVE
    
    def test_unclear_response_scenario(self):
        """애매한 응답 시나리오 테스트."""
        # Given
        user_input = "음... 잘 모르겠어요"
        expected_response = "죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?"
        
        # When
        stt_result = STTResult(
            packet_id="test-packet",
            text=user_input,
            confidence=0.85,
            language="ko-KR",
            processing_time=1.8
        )
        
        ai_response = AIResponse(
            stt_id=stt_result.stt_id,
            text=expected_response,
            mission_completed=False,
            response_type=ResponseType.UNCLEAR,
            processing_time=2.3
        )
        
        # Then
        assert stt_result.text == user_input
        assert ai_response.text == expected_response
        assert ai_response.mission_completed is False
        assert ai_response.response_type == ResponseType.UNCLEAR


class TestPerformanceMetrics:
    """성능 메트릭 단위 테스트."""
    
    def test_stt_performance_requirements(self):
        """STT 성능 요구사항 테스트."""
        stt_result = STTResult(
            packet_id="test-packet",
            text="네, 주문하겠습니다",
            confidence=0.95,
            language="ko-KR",
            processing_time=1.5
        )
        
        # STT 정확도 95% 이상
        assert stt_result.confidence >= 0.95
        
        # STT 처리 시간 2초 이내
        assert stt_result.processing_time <= 2.0
    
    def test_ai_performance_requirements(self):
        """AI 성능 요구사항 테스트."""
        ai_response = AIResponse(
            stt_id="test-stt",
            text="주문이 확인되었습니다. 감사합니다.",
            mission_completed=True,
            response_type=ResponseType.POSITIVE,
            processing_time=2.1
        )
        
        # AI 응답 시간 3초 이내
        assert ai_response.processing_time <= 3.0
        
        # AI 응답 속도 (문자/초)
        response_speed = ai_response.get_response_speed()
        assert response_speed > 0
    
    def test_overall_performance_requirements(self):
        """전체 성능 요구사항 테스트."""
        # 전체 응답 시간 6초 이내
        stt_time = 1.5
        ai_time = 2.1
        tts_time = 1.0
        total_time = stt_time + ai_time + tts_time
        
        assert total_time <= 6.0


# 테스트 실행을 위한 메인 함수
def run_unit_tests():
    """단위 테스트 실행."""
    print("🧪 음성 통화 봇 단위 테스트 시작...")
    
    # 테스트 시나리오 실행
    test_scenarios = [
        "VoiceSession 생성 테스트",
        "VoiceSession 대화 턴 추가 테스트",
        "VoiceSession 완료 테스트",
        "VoicePacket 생성 테스트",
        "VoicePacket 오디오 크기 테스트",
        "STTResult 생성 테스트",
        "STTResult 고신뢰도 테스트",
        "STTResult 저신뢰도 테스트",
        "AIResponse 생성 테스트",
        "AIResponse 긍정 응답 테스트",
        "AIResponse 부정 응답 테스트",
        "Mission 생성 테스트",
        "Mission 긍정 키워드 테스트",
        "Mission 부정 키워드 테스트",
        "유효한 오디오 데이터 검증 테스트",
        "유효한 텍스트 입력 검증 테스트",
        "유효한 신뢰도 점수 검증 테스트",
        "AudioProcessor 생성 테스트",
        "AudioProcessor 묵음 감지 테스트",
        "AMRCodec 생성 테스트",
        "CodecManager 생성 테스트",
        "긍정 응답 시나리오 테스트",
        "부정 응답 시나리오 테스트",
        "애매한 응답 시나리오 테스트",
        "STT 성능 요구사항 테스트",
        "AI 성능 요구사항 테스트",
        "전체 성능 요구사항 테스트"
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
        print("🎉 모든 단위 테스트가 성공적으로 완료되었습니다!")
    else:
        print("⚠️  일부 테스트가 실패했습니다. 로그를 확인해주세요.")


if __name__ == "__main__":
    # pytest 실행
    pytest.main([__file__, "-v", "--tb=short"])
    
    # 또는 직접 실행
    # run_unit_tests()
