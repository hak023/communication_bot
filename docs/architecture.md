# 음성 통화 봇 프로젝트 Architecture Document

## Introduction

### Starter Template or Existing Project
이 프로젝트는 신규 프로젝트(그린필드)로, 기존 코드베이스나 스타터 템플릿을 사용하지 않습니다. 음성 통화 봇의 특성상 실시간 UDP 통신, STT/TTS, AI 모델 연동이 필요한 맞춤형 아키텍처가 필요합니다.

**Decision:** N/A - 신규 프로젝트로 맞춤형 아키텍처 설계

### Change Log
| Date | Version | Description | Author |
|------|---------|-------------|--------|
| 2024-01-XX | 1.0 | Initial architecture design | Architect |
| 2025-09-24 | 1.1 | 로깅 시스템 개선 및 ElevenLabs 통합 | Architect |

## High Level Architecture

### Technical Summary
음성 통화 봇은 실시간 UDP 통신을 기반으로 한 이벤트 드리븐 아키텍처를 채택합니다. ElevenLabs STT/TTS와 AI 모델을 연동하여 음성 대화를 처리하며, 체계적인 로깅 시스템을 통해 모든 음성 데이터 처리를 추적합니다. 모놀리식 아키텍처로 시작하여 향후 마이크로서비스로 확장 가능한 구조를 설계합니다.

### High Level Overview
- **아키텍처 스타일**: 이벤트 드리븐 모놀리식
- **저장소 구조**: 모노레포
- **서비스 아키텍처**: 모놀리식 (향후 마이크로서비스 확장 가능)
- **주요 데이터 플로우**: UDP 음성 수신 → STT → AI 처리 → TTS → UDP 음성 전송
- **핵심 아키텍처 결정사항**: 
  - 실시간 처리를 위한 이벤트 드리븐 패턴
  - 외부 API 의존성 최소화를 위한 어댑터 패턴
  - 확장성을 고려한 컴포넌트 기반 설계
  - 체계적인 로깅을 위한 계층화된 로깅 시스템
  - ElevenLabs API 통합을 통한 고품질 음성 처리

### High Level Project Diagram
```mermaid
graph TB
    User[사용자] --> UDP[UDP 음성 패킷]
    UDP --> VoiceBot[음성 통화 봇]
    
    VoiceBot --> VoiceQueue[음성 큐]
    VoiceQueue --> STT[ElevenLabs STT]
    STT --> TextQueue[텍스트 큐]
    TextQueue --> AI[AI 모델]
    AI --> ResponseQueue[응답 큐]
    ResponseQueue --> TTS[ElevenLabs TTS]
    TTS --> UDPOut[UDP 음성 전송]
    UDPOut --> User
    
    VoiceBot --> MissionFile[미션 파일]
    VoiceBot --> Config[설정 파일]
    VoiceBot --> ProcessLogger[프로세스 로깅]
    VoiceBot --> TaskLogger[작업 로깅]
    
    subgraph "외부 서비스"
        STT
        AI
        TTS
    end
    
    subgraph "로컬 저장소"
        MissionFile
        Config
        ProcessLogger
        TaskLogger
    end
```

### Architectural and Design Patterns
- **이벤트 드리븐 아키텍처**: 실시간 음성 처리와 비동기 응답 생성을 위한 이벤트 기반 처리
- **어댑터 패턴**: 외부 API(ElevenLabs, AI 모델)와의 통합을 위한 어댑터 레이어
- **팩토리 패턴**: 다양한 음성 처리 컴포넌트의 생성과 관리
- **옵저버 패턴**: 음성 이벤트와 상태 변화에 대한 반응형 처리
- **커맨드 패턴**: 미션 실행과 대화 시나리오 처리를 위한 명령 패턴
- **로깅 패턴**: 계층화된 로깅 시스템을 통한 추적 가능한 아키텍처

## Tech Stack

### Cloud Infrastructure
- **Provider**: ElevenLabs API, 로컬 서버
- **Key Services**: ElevenLabs STT/TTS, 로컬 로깅 시스템
- **Deployment Regions**: 로컬 개발 환경

### Technology Stack Table
| Category | Technology | Version | Purpose | Rationale |
|----------|------------|---------|---------|-----------|
| **Language** | Python | 3.11.7 | Primary development language | 실시간 처리에 적합, AI/ML 생태계 풍부 |
| **Framework** | FastAPI | 0.104.1 | Web framework for API | 고성능, 자동 문서화, 타입 힌트 지원 |
| **Async Runtime** | asyncio | Built-in | 비동기 처리 | 실시간 음성 처리에 필수 |
| **UDP Library** | asyncio-dgram | 2.1.2 | UDP 통신 | 비동기 UDP 소켓 처리 |
| **Audio Processing** | pydub | 0.25.1 | 오디오 처리 | AMR 코덱 지원, 음성 변환 |
| **HTTP Client** | httpx | 0.25.2 | HTTP 클라이언트 | 비동기 HTTP 요청 |
| **Configuration** | pydantic | 2.5.0 | 설정 관리 | 타입 안전한 설정 검증 |
| **Logging** | Custom Logging System | 1.0 | 계층화된 로깅 | 프로세스/작업별 로깅, UDP 집계 |
| **Testing** | pytest | 7.4.3 | 테스트 프레임워크 | 비동기 테스트 지원 |
| **Code Quality** | black, isort, mypy | Latest | 코드 품질 도구 | 자동 포맷팅, 타입 체크 |

## Data Models

### VoiceSession
**Purpose:** 음성 대화 세션의 상태와 메타데이터 관리

**Key Attributes:**
- session_id: str - 고유 세션 식별자
- start_time: datetime - 세션 시작 시간
- end_time: Optional[datetime] - 세션 종료 시간
- status: SessionStatus - 세션 상태 (ACTIVE, COMPLETED, FAILED)
- mission_id: str - 수행 중인 미션 ID

**Relationships:**
- has_many VoicePackets
- has_many ConversationTurns
- belongs_to Mission

### VoicePacket
**Purpose:** UDP를 통해 전송되는 음성 패킷 데이터

**Key Attributes:**
- packet_id: str - 패킷 고유 식별자
- session_id: str - 세션 참조
- sequence_number: int - 패킷 순서
- audio_data: bytes - AMR 코덱으로 압축된 음성 데이터
- timestamp: datetime - 수신 시간
- is_silence: bool - 묵음 여부

**Relationships:**
- belongs_to VoiceSession
- has_one STTResult

### STTResult
**Purpose:** 음성을 텍스트로 변환한 결과

**Key Attributes:**
- stt_id: str - STT 결과 고유 식별자
- packet_id: str - 원본 패킷 참조
- text: str - 변환된 텍스트
- confidence: float - 신뢰도 점수 (0.0-1.0)
- language: str - 언어 코드 (ko-KR)
- processing_time: float - 처리 시간 (초)

**Relationships:**
- belongs_to VoicePacket
- has_one AIResponse

### AIResponse
**Purpose:** OpenAI GPT로부터 받은 응답 데이터

**Key Attributes:**
- response_id: str - 응답 고유 식별자
- stt_id: str - STT 결과 참조
- text: str - AI 응답 텍스트
- mission_completed: bool - 미션 완료 여부
- response_type: ResponseType - 응답 유형 (POSITIVE, NEGATIVE, UNCLEAR)
- processing_time: float - AI 처리 시간 (초)

**Relationships:**
- belongs_to STTResult
- has_one TTSResult

### Mission
**Purpose:** 수행할 미션 정보

**Key Attributes:**
- mission_id: str - 미션 고유 식별자
- title: str - 미션 제목
- description: str - 미션 설명
- expected_response: str - 예상 응답
- success_message: str - 성공 시 메시지
- failure_message: str - 실패 시 메시지
- max_retries: int - 최대 재시도 횟수

**Relationships:**
- has_many VoiceSessions

## Components

### VoicePacketHandler
**Responsibility:** UDP 패킷 수신 및 음성 큐 관리

**Key Interfaces:**
- `async def receive_packet(packet: VoicePacket) -> None`
- `async def process_silence_detection() -> bool`
- `async def get_audio_queue() -> List[VoicePacket]`

**Dependencies:** UDP 서버, 음성 큐, 묵음 감지기

**Technology Stack:** asyncio, asyncio-dgram, pydub

### STTService
**Responsibility:** Google Cloud STT API 연동 및 음성 인식

**Key Interfaces:**
- `async def transcribe_audio(audio_data: bytes) -> STTResult`
- `async def validate_audio_format(audio_data: bytes) -> bool`
- `async def get_supported_languages() -> List[str]`

**Dependencies:** Google Cloud STT API, 오디오 포맷 검증기

**Technology Stack:** httpx, Google Cloud Speech-to-Text API

### AIService
**Responsibility:** OpenAI GPT API 연동 및 대화 처리

**Key Interfaces:**
- `async def generate_response(text: str, mission: Mission) -> AIResponse`
- `async def classify_response(text: str) -> ResponseType`
- `async def check_mission_completion(response: AIResponse) -> bool`

**Dependencies:** OpenAI GPT API, 미션 파서, 응답 분류기

**Technology Stack:** httpx, OpenAI API, pydantic

### TTSService
**Responsibility:** Google Cloud TTS API 연동 및 음성 합성

**Key Interfaces:**
- `async def synthesize_speech(text: str) -> bytes`
- `async def get_available_voices() -> List[Voice]`
- `async def configure_voice_settings(voice: Voice) -> None`

**Dependencies:** Google Cloud TTS API, AMR 코덱 인코더

**Technology Stack:** httpx, Google Cloud Text-to-Speech API, pydub

### MissionManager
**Responsibility:** 미션 파일 로딩 및 미션 상태 관리

**Key Interfaces:**
- `async def load_mission(mission_file: str) -> Mission`
- `async def validate_mission(mission: Mission) -> bool`
- `async def get_current_mission() -> Optional[Mission]`

**Dependencies:** 파일 시스템, 미션 파서

**Technology Stack:** pydantic, pathlib

### ConversationManager
**Responsibility:** 대화 플로우 관리 및 상태 추적

**Key Interfaces:**
- `async def start_conversation(session_id: str) -> VoiceSession`
- `async def process_conversation_turn(session: VoiceSession, response: AIResponse) -> ConversationState`
- `async def end_conversation(session: VoiceSession) -> ConversationResult`

**Dependencies:** VoiceSession, AIResponse, MissionManager

**Technology Stack:** asyncio, pydantic

## Logging System Architecture

### 로깅 시스템 개요
체계적인 로깅을 통해 모든 음성 데이터 처리를 추적하고 모니터링할 수 있는 계층화된 로깅 시스템을 구현합니다.

### 로깅 계층 구조
```
LoggingSystem
├── Process Logging (프로세스 로깅)
│   ├── 하루 단위 로그 파일 (logs/process/process_YYYY-MM-DD.log)
│   ├── STT/TTS 변환 결과 기록
│   ├── UDP 패킷 집계 정보 (10초 단위)
│   └── AI 모델 프롬프트/응답 기록
├── Task Logging (작업 로깅)
│   ├── 작업별 별도 파일 (logs/tasks/{작업명}_{타임스탬프}.log)
│   ├── 작업 시작/종료 시간 추적
│   ├── 소요 시간 자동 계산
│   └── 작업 결과 상세 기록
└── Console Output (콘솔 출력)
    ├── UDP 패킷 집계 정보 (10초 단위)
    ├── STT/TTS 변환 결과 요약
    └── AI 모델 처리 결과
```

### 로깅 컴포넌트

#### LoggingSystem 클래스
**Responsibility:** 통합 로깅 시스템 관리

**Key Interfaces:**
- `log_udp_packet(packet_size: int, destination: str) -> None`
- `log_stt_result(text: str, confidence: float, audio_size: int) -> None`
- `log_tts_result(text: str, audio_size: int, voice_id: str) -> None`
- `log_ai_prompt(prompt: str, model: str, response: str) -> None`
- `create_task_logger(task_name: str) -> logging.Logger`

**Dependencies:** Python logging, threading, datetime

**Technology Stack:** Python logging, threading, pathlib

#### UDP 패킷 집계 시스템
**Responsibility:** 실시간 UDP 패킷 모니터링 및 집계

**Key Features:**
- 10초 단위 자동 집계
- 총 패킷 수, 크기, 평균 크기 계산
- 실시간 콘솔 출력
- 프로세스 로그에 상세 기록

#### 작업 로깅 시스템
**Responsibility:** 개별 작업의 상세 추적

**Key Features:**
- 작업별 별도 로그 파일 생성
- 시작/종료 시간 자동 추적
- 소요 시간 자동 계산
- 작업 결과 상세 기록

## External APIs

### ElevenLabs Speech-to-Text API
- **Purpose:** 음성을 텍스트로 변환
- **Documentation:** https://elevenlabs.io/docs/speech-to-text
- **Base URL(s):** https://api.elevenlabs.io/v1/speech-to-text
- **Authentication:** API Key (xi-api-key)
- **Rate Limits:** 계정별 제한

**Key Endpoints Used:**
- `POST /v1/speech-to-text` - 음성 인식 요청

**Integration Notes:** 다국어 지원, 실시간 스트리밍, 신뢰도 점수 제공

### ElevenLabs Text-to-Speech API
- **Purpose:** 텍스트를 음성으로 변환
- **Documentation:** https://elevenlabs.io/docs/text-to-speech
- **Base URL(s):** https://api.elevenlabs.io/v1/text-to-speech/{voice_id}
- **Authentication:** API Key (xi-api-key)
- **Rate Limits:** 계정별 제한

**Key Endpoints Used:**
- `POST /v1/text-to-speech/{voice_id}` - 음성 합성 요청

**Integration Notes:** 고품질 음성 합성, 다양한 음성 옵션, MP3 출력 지원

### AI 모델 API (시뮬레이션)
- **Purpose:** 대화 응답 생성 및 미션 처리
- **Documentation:** 내부 시뮬레이션
- **Base URL(s):** 로컬 처리
- **Authentication:** N/A
- **Rate Limits:** N/A

**Integration Notes:** 로컬 시뮬레이션, 미션 기반 응답 생성

## Core Workflows

### 음성 대화 처리 워크플로우
```mermaid
sequenceDiagram
    participant User
    participant UDP as UDP Server
    participant VH as VoiceHandler
    participant STT as STT Service
    participant AI as AI Service
    participant TTS as TTS Service
    
    User->>UDP: 음성 패킷 전송
    UDP->>VH: 패킷 수신
    VH->>VH: 묵음 감지 (2초)
    VH->>STT: 음성 데이터 전송
    STT->>STT: ElevenLabs STT 호출
    STT->>AI: 텍스트 + 미션 전송
    AI->>AI: AI 모델 처리
    AI->>TTS: 응답 텍스트 전송
    TTS->>TTS: ElevenLabs TTS 호출
    TTS->>UDP: AMR 코덱 음성 데이터
    UDP->>User: 음성 응답 전송
```

### 미션 완료 처리 워크플로우
```mermaid
sequenceDiagram
    participant AI as AI Service
    participant CM as ConversationManager
    participant MM as MissionManager
    participant Logger as Logging System
    
    AI->>AI: 응답 분석
    AI->>CM: 미션 완료 상태 전달
    CM->>MM: 미션 상태 업데이트
    CM->>Logger: 완료 로그 기록
    CM->>CM: 세션 종료 처리
```

## Database Schema

이 프로젝트는 실시간 음성 처리에 특화되어 있어 별도의 영구 데이터베이스가 필요하지 않습니다. 대신 다음과 같은 데이터 저장 방식을 사용합니다:

### 메모리 기반 세션 저장소
```python
# 세션 데이터 구조
class VoiceSession:
    session_id: str
    start_time: datetime
    status: SessionStatus
    mission_id: str
    conversation_history: List[ConversationTurn]
    audio_buffer: List[VoicePacket]
```

### 파일 기반 설정 및 로깅
- **설정 파일**: YAML 형식의 config.yaml
- **미션 파일**: JSON 형식의 mission.json
- **프로세스 로그**: 하루 단위 로그 파일 (logs/process/process_YYYY-MM-DD.log)
- **작업 로그**: 작업별 별도 파일 (logs/tasks/{작업명}_{타임스탬프}.log)

## Source Tree

```
voice-communication-bot/
├── src/
│   ├── __init__.py
│   ├── main.py                     # 애플리케이션 진입점
│   ├── config/
│   │   ├── __init__.py
│   │   ├── settings.py             # 설정 관리
│   │   └── logging.py              # 로깅 설정
│   ├── core/
│   │   ├── __init__.py
│   │   ├── udp_server.py           # UDP 서버
│   │   ├── voice_handler.py        # 음성 처리 핸들러
│   │   └── conversation_manager.py  # 대화 관리
│   ├── services/
│   │   ├── __init__.py
│   │   ├── stt_service.py          # STT 서비스
│   │   ├── tts_service.py          # TTS 서비스
│   │   ├── ai_service.py           # AI 서비스
│   │   └── mission_service.py      # 미션 관리
│   ├── models/
│   │   ├── __init__.py
│   │   ├── voice_session.py        # 세션 모델
│   │   ├── voice_packet.py         # 패킷 모델
│   │   ├── stt_result.py           # STT 결과 모델
│   │   ├── ai_response.py          # AI 응답 모델
│   │   └── mission.py              # 미션 모델
│   ├── adapters/
│   │   ├── __init__.py
│   │   ├── google_cloud_adapter.py  # Google Cloud 어댑터
│   │   └── openai_adapter.py       # OpenAI 어댑터
│   └── utils/
│       ├── __init__.py
│       ├── audio_utils.py          # 오디오 유틸리티
│       ├── codec_utils.py          # 코덱 유틸리티
│       └── validation.py           # 검증 유틸리티
├── config/
│   ├── config.yaml                 # 메인 설정 파일
│   ├── mission.json               # 미션 정의 파일
│   └── elevenlabs_config.env      # ElevenLabs API 설정
├── logs/
│   ├── process/                    # 프로세스 로그 (하루 단위)
│   │   └── process_YYYY-MM-DD.log
│   └── tasks/                      # 작업 로그 (작업별)
│       └── {작업명}_{타임스탬프}.log
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── test_voice_handler.py
│   │   ├── test_stt_service.py
│   │   ├── test_ai_service.py
│   │   └── test_tts_service.py
│   ├── integration/
│   │   ├── test_udp_communication.py
│   │   └── test_end_to_end.py
│   └── fixtures/
│       ├── sample_audio.wav
│       └── test_mission.json
├── scripts/
│   ├── start_server.py             # 서버 시작 스크립트
│   ├── test_mission.py             # 미션 테스트 스크립트
│   └── health_check.py             # 헬스 체크 스크립트
├── docs/
│   ├── architecture.md
│   ├── api.md
│   └── deployment.md
├── requirements.txt
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Infrastructure and Deployment

### Infrastructure as Code
- **Tool:** Docker + docker-compose
- **Location:** `docker/`
- **Approach:** 컨테이너 기반 배포

### Deployment Strategy
- **Strategy:** Docker 컨테이너 배포
- **CI/CD Platform:** GitHub Actions
- **Pipeline Configuration:** `.github/workflows/`

### Environments
- **Development:** 로컬 Docker 환경
- **Staging:** 클라우드 스테이징 환경
- **Production:** 클라우드 프로덕션 환경

### Environment Promotion Flow
```
Development → Staging → Production
     ↓           ↓         ↓
   Local      Cloud     Cloud
   Docker     Staging   Production
```

### Rollback Strategy
- **Primary Method:** Docker 이미지 롤백
- **Trigger Conditions:** 에러율 5% 초과, 응답 시간 10초 초과
- **Recovery Time Objective:** 5분 이내

## Error Handling Strategy

### General Approach
- **Error Model:** 예외 기반 에러 처리
- **Exception Hierarchy:** 계층적 예외 구조 (BaseException → CustomException → SpecificException)
- **Error Propagation:** 로깅 후 상위 레벨로 전파

### Logging Standards
- **Library:** Custom Logging System
- **Format:** 구조화된 로그 형식
- **Levels:** DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Required Context:**
  - Process Logging: 하루 단위 파일, STT/TTS 결과, UDP 집계
  - Task Logging: 작업별 파일, 소요 시간, 결과 추적
  - Console Output: 10초 단위 UDP 집계, 변환 결과 요약

### Error Handling Patterns

#### External API Errors
- **Retry Policy:** 지수 백오프 (1초, 2초, 4초, 8초)
- **Circuit Breaker:** 5회 연속 실패 시 30초 차단
- **Timeout Configuration:** STT 30초, TTS 30초, AI 30초
- **Error Translation:** ElevenLabs API 오류를 내부 오류 코드로 매핑

#### Business Logic Errors
- **Custom Exceptions:** VoiceProcessingError, MissionCompletionError, ConversationTimeoutError
- **User-Facing Errors:** 사용자 친화적 오류 메시지
- **Error Codes:** 4자리 숫자 코드 (1000-9999)

#### Data Consistency
- **Transaction Strategy:** 세션 기반 상태 관리
- **Compensation Logic:** 실패 시 이전 상태로 롤백
- **Idempotency:** 패킷 재전송 시 중복 처리 방지

## Coding Standards

### Core Standards
- **Languages & Runtimes:** Python 3.11.7, asyncio
- **Style & Linting:** black, isort, mypy, flake8
- **Test Organization:** pytest, 테스트 파일은 `test_*.py` 형식

### Critical Rules
- **로깅 규칙:** 모든 외부 API 호출은 로깅 필수, 계층화된 로깅 시스템 사용
- **비동기 처리:** 모든 I/O 작업은 async/await 사용
- **타입 힌트:** 모든 함수에 타입 힌트 필수
- **에러 처리:** 모든 외부 API 호출에 try-catch 필수
- **설정 관리:** 하드코딩 금지, 모든 설정은 config 파일에서
- **UDP 로깅:** 10초 단위 집계, 개별 패킷 로그 제거
- **작업 추적:** 모든 작업에 대해 시작/종료 시간 및 소요 시간 기록

## Test Strategy and Standards

### Testing Philosophy
- **Approach:** 테스트 주도 개발 (TDD)
- **Coverage Goals:** 단위 테스트 90%, 통합 테스트 80%
- **Test Pyramid:** 단위 테스트 70%, 통합 테스트 20%, E2E 테스트 10%

### Test Types and Organization

#### Unit Tests
- **Framework:** pytest 7.4.3
- **File Convention:** `test_*.py`
- **Location:** `tests/unit/`
- **Mocking Library:** pytest-mock
- **Coverage Requirement:** 90%

**AI Agent Requirements:**
- 모든 public 메서드에 대한 테스트 생성
- 엣지 케이스와 에러 조건 커버
- AAA 패턴 (Arrange, Act, Assert) 준수
- 모든 외부 의존성 모킹

#### Integration Tests
- **Scope:** UDP 통신, 외부 API 연동
- **Location:** `tests/integration/`
- **Test Infrastructure:**
  - **Google Cloud APIs:** Mock 서버 사용
  - **OpenAI API:** Mock 서버 사용
  - **UDP 통신:** 테스트용 UDP 서버

#### End-to-End Tests
- **Framework:** pytest + asyncio
- **Scope:** 전체 음성 대화 플로우
- **Environment:** Docker 테스트 환경
- **Test Data:** 샘플 오디오 파일, 테스트 미션

### Test Data Management
- **Strategy:** 픽스처 기반 테스트 데이터
- **Fixtures:** `tests/fixtures/`
- **Factories:** pytest-factoryboy 사용
- **Cleanup:** 각 테스트 후 자동 정리

### Continuous Testing
- **CI Integration:** GitHub Actions에서 모든 테스트 실행
- **Performance Tests:** 부하 테스트 (pytest-benchmark)
- **Security Tests:** 의존성 취약점 스캔

## Security

### Input Validation
- **Validation Library:** pydantic
- **Validation Location:** API 경계에서 검증
- **Required Rules:**
  - 모든 외부 입력 검증 필수
  - API 경계에서 처리 전 검증
  - 화이트리스트 방식 선호

### Authentication & Authorization
- **Auth Method:** API 키 기반 인증
- **Session Management:** 세션 기반 상태 관리
- **Required Patterns:**
  - 모든 외부 API 호출에 인증 헤더 포함
  - 세션 타임아웃 30분

### Secrets Management
- **Development:** .env 파일 사용
- **Production:** 환경 변수 또는 시크릿 관리 서비스
- **Code Requirements:**
  - 절대 하드코딩 금지
  - 설정 서비스를 통해서만 접근
  - 로그나 에러 메시지에 시크릿 포함 금지

### API Security
- **Rate Limiting:** 세션당 100 requests/minute
- **CORS Policy:** 필요한 도메인만 허용
- **Security Headers:** X-Content-Type-Options, X-Frame-Options
- **HTTPS Enforcement:** 모든 외부 통신 HTTPS 필수

### Data Protection
- **Encryption at Rest:** 민감한 데이터 암호화 저장
- **Encryption in Transit:** TLS 1.3 사용
- **PII Handling:** 개인정보 최소 수집, 자동 삭제
- **Logging Restrictions:** 민감한 정보 로깅 금지

### Dependency Security
- **Scanning Tool:** safety, bandit
- **Update Policy:** 월 1회 의존성 업데이트
- **Approval Process:** 새로운 의존성 추가 시 보안 검토

### Security Testing
- **SAST Tool:** bandit (정적 분석)
- **DAST Tool:** OWASP ZAP (동적 분석)
- **Penetration Testing:** 분기별 보안 테스트

## Next Steps

### Architect Prompt
음성 통화 봇 프로젝트의 백엔드 아키텍처가 완성되었습니다. 로깅 시스템 개선 및 ElevenLabs 통합이 반영되었습니다. 이제 다음 단계를 진행해주세요:

1. **로깅 시스템 구현**: 계층화된 로깅 시스템 완전 구현
2. **ElevenLabs 통합**: STT/TTS 서비스 ElevenLabs API 연동
3. **UDP 패킷 집계**: 10초 단위 UDP 패킷 모니터링 시스템
4. **작업 추적 시스템**: 작업별 로깅 및 성능 모니터링
5. **테스트 환경 구축**: 로깅 시스템을 포함한 통합 테스트

### 주요 개선사항 (v1.1)
- **로깅 시스템**: 계층화된 로깅 (프로세스/작업/콘솔)
- **ElevenLabs 통합**: Google Cloud에서 ElevenLabs로 전환
- **UDP 집계**: 10초 단위 패킷 모니터링
- **작업 추적**: 개별 작업의 상세 로깅 및 성능 측정
- **콘솔 출력**: 깔끔한 집계 정보 표시

이 아키텍처 문서를 기반으로 개발을 시작할 수 있습니다. 추가 질문이나 수정사항이 있으시면 언제든 말씀해주세요.
