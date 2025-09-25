# 음성 통화 봇 (Voice Communication Bot)

음성으로 사용자와 전화를 할 수 있는 봇을 개발하여, 별도 파일로 지정된 미션을 수행하는 시스템입니다.

## 🚀 주요 기능

- **실시간 음성 통화**: UDP 기반 실시간 음성 패킷 통신
- **음성 인식 (STT)**: Google Cloud Speech-to-Text를 사용한 한글 음성 인식
- **음성 합성 (TTS)**: Google Cloud Text-to-Speech를 사용한 한글 음성 합성
- **AI 대화 처리**: OpenAI GPT를 사용한 지능형 대화 응답
- **미션 기반 대화**: JSON 파일로 정의된 미션 수행
- **AMR 코덱**: 효율적인 음성 압축 및 전송

## 🏗️ 아키텍처

### 기술 스택
- **언어**: Python 3.11.7
- **프레임워크**: FastAPI, asyncio
- **음성 처리**: Google Cloud STT/TTS, pydub
- **AI**: OpenAI GPT-4
- **통신**: UDP (asyncio-dgram)
- **로깅**: structlog
- **컨테이너**: Docker

### 시스템 구조
```
사용자 → UDP 음성 패킷 → 음성 통화 봇
                    ↓
            음성 큐 → STT → AI → TTS → UDP 응답
                    ↓
            미션 파일 + 설정 파일 + 로깅
```

## 📋 요구사항

### 시스템 요구사항
- Python 3.11.7+
- Docker (선택사항)
- ffmpeg (오디오 처리용)

### API 키 설정
- Google Cloud Platform 계정 및 서비스 계정 키
- OpenAI API 키

## 🛠️ 설치 및 실행

### 1. 저장소 클론
```bash
git clone <repository-url>
cd voice-communication-bot
```

### 2. 가상환경 설정
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 또는
venv\\Scripts\\activate  # Windows
```

### 3. 의존성 설치
```bash
pip install -r requirements.txt
```

### 4. 환경 변수 설정
```bash
# .env 파일 생성
GOOGLE_CLOUD_PROJECT_ID=your-project-id
GOOGLE_CLOUD_CREDENTIALS_PATH=path/to/service-account-key.json
OPENAI_API_KEY=your-openai-api-key
```

### 5. 설정 파일 구성
- `config/config.yaml`: 애플리케이션 설정
- `config/mission.json`: 미션 정의

### 6. 실행
```bash
# 직접 실행
python src/main.py

# 또는 Docker 사용
docker-compose up -d
```

## 📁 프로젝트 구조

```
voice-communication-bot/
├── src/                    # 소스 코드
│   ├── config/            # 설정 관리
│   ├── core/              # 핵심 컴포넌트
│   ├── services/          # 외부 서비스 연동
│   ├── models/            # 데이터 모델
│   ├── utils/             # 유틸리티
│   └── main.py            # 메인 애플리케이션
├── config/                # 설정 파일
├── tests/                 # 테스트 코드
├── scripts/               # 스크립트
├── docs/                  # 문서
├── requirements.txt       # Python 의존성
├── Dockerfile            # Docker 설정
├── docker-compose.yml    # Docker Compose 설정
└── README.md             # 프로젝트 문서
```

## 🔧 설정

### UDP 서버 설정
```yaml
udp:
  host: "0.0.0.0"
  port: 8080
  buffer_size: 4096
  timeout: 30.0
```

### Google Cloud 설정
```yaml
google_cloud:
  project_id: "your-project-id"
  stt_language: "ko-KR"
  tts_language: "ko-KR"
  tts_voice: "ko-KR-Wavenet-A"
```

### OpenAI 설정
```yaml
openai:
  api_key: "your-api-key"
  model: "gpt-4"
  max_tokens: 1000
  temperature: 0.7
```

## 📝 미션 정의

미션은 JSON 파일로 정의됩니다:

```json
{
  "mission_id": "order_confirmation",
  "title": "주문 확인 미션",
  "description": "고객의 주문을 확인하고 승인 또는 취소를 받는 미션",
  "expected_response": "고객이 주문을 승인하거나 취소하는 명확한 응답",
  "success_message": "주문이 확인되었습니다. 감사합니다.",
  "failure_message": "주문이 취소되었습니다.",
  "max_retries": 3,
  "timeout_seconds": 300,
  "keywords": ["네", "예", "좋습니다", "알겠습니다"],
  "negative_keywords": ["아니요", "싫습니다", "취소", "안됩니다"],
  "is_active": true
}
```

## 🧪 테스트

### 단위 테스트 실행
```bash
pytest tests/unit/ -v
```

### 통합 테스트 실행
```bash
pytest tests/integration/ -v
```

### 전체 테스트 실행
```bash
pytest tests/ -v --cov=src
```

## 🐳 Docker 사용

### 개발 환경
```bash
docker-compose --profile dev up -d
```

### 프로덕션 환경
```bash
docker-compose up -d
```

### 헬스 체크
```bash
docker-compose exec voice-bot python scripts/health_check.py
```

## 📊 모니터링

### 로그 확인
```bash
# Docker 환경
docker-compose logs -f voice-bot

# 직접 실행
tail -f logs/voice_bot.log
```

### 상태 확인
```bash
# 헬스 체크
python scripts/health_check.py

# Docker 헬스 체크
docker-compose ps
```

## 🔒 보안

### API 키 보안
- 환경 변수 사용
- Docker 시크릿 사용
- 로그에 민감한 정보 포함 금지

### 네트워크 보안
- UDP 포트 제한
- 방화벽 설정
- TLS 통신 (외부 API)

## 🚀 배포

### 프로덕션 배포
1. 환경 변수 설정
2. Docker 이미지 빌드
3. 컨테이너 실행
4. 헬스 체크 확인

### CI/CD 파이프라인
- GitHub Actions 설정
- 자동 테스트 실행
- Docker 이미지 빌드 및 푸시

## 📈 성능 최적화

### 음성 처리 최적화
- AMR 코덱 사용
- 묵음 감지 최적화
- 비동기 처리

### 메모리 관리
- 세션 타임아웃
- 자동 정리
- 리소스 모니터링

## 🐛 문제 해결

### 일반적인 문제
1. **UDP 서버 시작 실패**: 포트 충돌 확인
2. **STT/TTS 오류**: API 키 및 권한 확인
3. **AI 응답 오류**: OpenAI API 키 및 할당량 확인

### 로그 분석
```bash
# 에러 로그 확인
grep "ERROR" logs/voice_bot.log

# 특정 세션 로그 확인
grep "session_id" logs/voice_bot.log
```

## 📚 API 문서

### 주요 엔드포인트
- UDP: `udp://localhost:8080`
- 헬스 체크: `python scripts/health_check.py`

### 데이터 모델
- `VoiceSession`: 음성 세션 관리
- `VoicePacket`: UDP 패킷 데이터
- `STTResult`: 음성 인식 결과
- `AIResponse`: AI 응답 데이터
- `Mission`: 미션 정의

## 🤝 기여하기

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 라이선스

MIT License

## 📞 지원

문제가 있으시면 이슈를 생성해주세요.

---

**음성 통화 봇** - AI 기반 음성 대화 시스템
