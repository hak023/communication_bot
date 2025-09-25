# 간단한 프론트엔드 서버 시작 스크립트

Write-Host "🌐 음성 통화 봇 프론트엔드 서버 시작" -ForegroundColor Green

# 환경 변수 설정
$env:ENVIRONMENT = "development"
$env:DEBUG = "true"
$env:UDP_HOST = "0.0.0.0"
$env:UDP_PORT = "8080"
$env:GOOGLE_CLOUD_PROJECT_ID = "test-project"
$env:OPENAI_API_KEY = "test-api-key"
$env:LOG_LEVEL = "INFO"

Write-Host "🎨 웹 인터페이스: http://localhost:8000" -ForegroundColor Cyan
Write-Host "📚 API 문서: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "🧪 테스트 시나리오: http://localhost:8000" -ForegroundColor Cyan
Write-Host "⏹️  종료: Ctrl+C" -ForegroundColor Yellow

# 서버 실행
python -m uvicorn frontend.server:app --host 0.0.0.0 --port 8000 --reload
