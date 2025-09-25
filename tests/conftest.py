"""pytest 설정 및 픽스처 정의."""

import pytest
import asyncio
from pathlib import Path
from unittest.mock import Mock, AsyncMock

# 테스트 대상 모듈 import
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.models import VoiceSession, VoicePacket, STTResult, AIResponse, ResponseType, Mission, SessionStatus


@pytest.fixture(scope="session")
def event_loop():
    """이벤트 루프 픽스처."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_voice_session():
    """샘플 음성 세션 픽스처."""
    return VoiceSession(
        session_id="test-session-001",
        mission_id="order_confirmation"
    )


@pytest.fixture
def sample_voice_packet():
    """샘플 음성 패킷 픽스처."""
    return VoicePacket(
        session_id="test-session-001",
        sequence_number=1,
        audio_data=b"test_audio_data",
        is_silence=False
    )


@pytest.fixture
def sample_stt_result():
    """샘플 STT 결과 픽스처."""
    return STTResult(
        packet_id="test-packet-001",
        text="네, 주문하겠습니다",
        confidence=0.95,
        language="ko-KR",
        processing_time=1.5
    )


@pytest.fixture
def sample_ai_response():
    """샘플 AI 응답 픽스처."""
    return AIResponse(
        stt_id="test-stt-001",
        text="주문이 확인되었습니다. 감사합니다.",
        mission_completed=True,
        response_type=ResponseType.POSITIVE,
        processing_time=2.1
    )


@pytest.fixture
def sample_mission():
    """샘플 미션 픽스처."""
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
def mock_stt_service():
    """Mock STT 서비스 픽스처."""
    service = Mock()
    service.transcribe_audio = AsyncMock()
    return service


@pytest.fixture
def mock_tts_service():
    """Mock TTS 서비스 픽스처."""
    service = Mock()
    service.synthesize_speech = AsyncMock()
    return service


@pytest.fixture
def mock_ai_service():
    """Mock AI 서비스 픽스처."""
    service = Mock()
    service.generate_response = AsyncMock()
    return service


@pytest.fixture
def mock_mission_service():
    """Mock 미션 서비스 픽스처."""
    service = Mock()
    service.get_current_mission = AsyncMock()
    service.get_mission_by_id = AsyncMock()
    return service


@pytest.fixture
def test_audio_data():
    """테스트용 오디오 데이터 픽스처."""
    return b"test_audio_data_for_testing"


@pytest.fixture
def test_text_input():
    """테스트용 텍스트 입력 픽스처."""
    return "네, 주문하겠습니다"


@pytest.fixture
def test_positive_scenario():
    """긍정 시나리오 테스트 데이터 픽스처."""
    return {
        "input": "네, 주문하겠습니다",
        "expected_stt": "네, 주문하겠습니다",
        "expected_ai": {
            "text": "주문이 확인되었습니다. 감사합니다.",
            "response_type": ResponseType.POSITIVE,
            "mission_completed": True
        },
        "expected_tts": "주문이 확인되었습니다. 감사합니다."
    }


@pytest.fixture
def test_negative_scenario():
    """부정 시나리오 테스트 데이터 픽스처."""
    return {
        "input": "아니요, 취소하겠습니다",
        "expected_stt": "아니요, 취소하겠습니다",
        "expected_ai": {
            "text": "주문이 취소되었습니다.",
            "response_type": ResponseType.NEGATIVE,
            "mission_completed": True
        },
        "expected_tts": "주문이 취소되었습니다."
    }


@pytest.fixture
def test_unclear_scenario():
    """애매한 시나리오 테스트 데이터 픽스처."""
    return {
        "input": "음... 잘 모르겠어요",
        "expected_stt": "음... 잘 모르겠어요",
        "expected_ai": {
            "text": "죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?",
            "response_type": ResponseType.UNCLEAR,
            "mission_completed": False
        },
        "expected_tts": "죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?"
    }


@pytest.fixture
def performance_requirements():
    """성능 요구사항 픽스처."""
    return {
        "stt_accuracy": 0.95,  # 95% 이상
        "stt_processing_time": 2.0,  # 2초 이내
        "ai_processing_time": 3.0,  # 3초 이내
        "tts_processing_time": 1.0,  # 1초 이내
        "total_response_time": 6.0,  # 6초 이내
        "mission_completion_rate": 0.90  # 90% 이상
    }


@pytest.fixture
def test_config():
    """테스트용 설정 픽스처."""
    return {
        "udp": {
            "host": "0.0.0.0",
            "port": 8080,
            "buffer_size": 4096,
            "timeout": 30.0
        },
        "google_cloud": {
            "project_id": "test-project",
            "stt_language": "ko-KR",
            "tts_language": "ko-KR",
            "tts_voice": "ko-KR-Wavenet-A"
        },
        "openai": {
            "api_key": "test-api-key",
            "model": "gpt-4",
            "max_tokens": 1000,
            "temperature": 0.7
        },
        "audio": {
            "sample_rate": 16000,
            "channels": 1,
            "silence_threshold": 2.0,
            "max_audio_duration": 60.0
        }
    }


# pytest 설정
def pytest_configure(config):
    """pytest 설정."""
    config.addinivalue_line(
        "markers", "unit: 단위 테스트"
    )
    config.addinivalue_line(
        "markers", "integration: 통합 테스트"
    )
    config.addinivalue_line(
        "markers", "e2e: End-to-End 테스트"
    )
    config.addinivalue_line(
        "markers", "slow: 느린 테스트"
    )


def pytest_collection_modifyitems(config, items):
    """테스트 아이템 수정."""
    for item in items:
        # 파일명 기반으로 마커 자동 할당
        if "test_voice_bot_unit" in item.nodeid:
            item.add_marker(pytest.mark.unit)
        elif "test_voice_bot_integration" in item.nodeid:
            item.add_marker(pytest.mark.integration)
        elif "test_voice_bot_e2e" in item.nodeid:
            item.add_marker(pytest.mark.e2e)
        
        # 느린 테스트 마커
        if "performance" in item.nodeid or "load" in item.nodeid:
            item.add_marker(pytest.mark.slow)


# 테스트 헬퍼 함수
def create_test_voice_packet(session_id: str, audio_data: bytes, sequence: int = 1) -> VoicePacket:
    """테스트용 음성 패킷 생성."""
    return VoicePacket(
        session_id=session_id,
        sequence_number=sequence,
        audio_data=audio_data,
        is_silence=False
    )


def create_test_stt_result(text: str, confidence: float = 0.95) -> STTResult:
    """테스트용 STT 결과 생성."""
    return STTResult(
        packet_id="test-packet",
        text=text,
        confidence=confidence,
        language="ko-KR",
        processing_time=1.5
    )


def create_test_ai_response(text: str, response_type: ResponseType, mission_completed: bool = True) -> AIResponse:
    """테스트용 AI 응답 생성."""
    return AIResponse(
        stt_id="test-stt",
        text=text,
        mission_completed=mission_completed,
        response_type=response_type,
        processing_time=2.0
    )


def create_test_mission(mission_id: str = "test_mission") -> Mission:
    """테스트용 미션 생성."""
    return Mission(
        mission_id=mission_id,
        title="테스트 미션",
        description="테스트용 미션입니다.",
        expected_response="테스트 응답",
        success_message="테스트 성공 메시지",
        failure_message="테스트 실패 메시지",
        max_retries=3,
        timeout_seconds=300,
        keywords=["네", "예"],
        negative_keywords=["아니요", "취소"],
        is_active=True
    )


# 테스트 데이터 생성기
class TestDataGenerator:
    """테스트 데이터 생성기 클래스."""
    
    @staticmethod
    def generate_voice_packets(count: int, session_id: str = "test-session") -> list:
        """음성 패킷 리스트 생성."""
        packets = []
        for i in range(count):
            packet = VoicePacket(
                session_id=session_id,
                sequence_number=i + 1,
                audio_data=f"audio_data_{i}".encode(),
                is_silence=False
            )
            packets.append(packet)
        return packets
    
    @staticmethod
    def generate_conversation_history(session: VoiceSession, turns: int = 3) -> None:
        """대화 히스토리 생성."""
        for i in range(turns):
            session.add_conversation_turn(
                user_input=f"사용자 입력 {i+1}",
                bot_response=f"봇 응답 {i+1}",
                response_type="POSITIVE",
                processing_time=2.0
            )
    
    @staticmethod
    def generate_test_scenarios() -> list:
        """테스트 시나리오 생성."""
        return [
            {
                "name": "긍정 응답",
                "input": "네, 주문하겠습니다",
                "expected_type": ResponseType.POSITIVE,
                "mission_completed": True
            },
            {
                "name": "부정 응답",
                "input": "아니요, 취소하겠습니다",
                "expected_type": ResponseType.NEGATIVE,
                "mission_completed": True
            },
            {
                "name": "애매한 응답",
                "input": "음... 잘 모르겠어요",
                "expected_type": ResponseType.UNCLEAR,
                "mission_completed": False
            }
        ]


# 테스트 유틸리티 함수
def assert_voice_packet_valid(packet: VoicePacket) -> None:
    """음성 패킷 유효성 검증."""
    assert packet.session_id is not None
    assert packet.sequence_number > 0
    assert packet.audio_data is not None
    assert len(packet.audio_data) > 0


def assert_stt_result_valid(result: STTResult) -> None:
    """STT 결과 유효성 검증."""
    assert result.packet_id is not None
    assert result.text is not None
    assert 0.0 <= result.confidence <= 1.0
    assert result.language is not None
    assert result.processing_time > 0


def assert_ai_response_valid(response: AIResponse) -> None:
    """AI 응답 유효성 검증."""
    assert response.stt_id is not None
    assert response.text is not None
    assert response.response_type is not None
    assert response.processing_time > 0


def assert_mission_valid(mission: Mission) -> None:
    """미션 유효성 검증."""
    assert mission.mission_id is not None
    assert mission.title is not None
    assert mission.description is not None
    assert mission.max_retries > 0
    assert mission.timeout_seconds > 0
    assert mission.is_active is not None
