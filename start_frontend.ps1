# 음성 통화 봇 프론트엔드 서버 시작 스크립트
# PowerShell 실행 스크립트

Write-Host "🌐 음성 통화 봇 프론트엔드 서버를 시작합니다..." -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan

# 현재 디렉토리 확인
$currentDir = Get-Location
Write-Host "📁 현재 디렉토리: $currentDir" -ForegroundColor Yellow

# Python 환경 확인
Write-Host "🐍 Python 환경 확인 중..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version
    Write-Host "✅ Python 버전: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Python이 설치되지 않았거나 PATH에 없습니다." -ForegroundColor Red
    Write-Host "💡 Python 3.11 이상을 설치해주세요." -ForegroundColor Yellow
    exit 1
}

# 필요한 패키지 확인
Write-Host "📦 필요한 패키지 확인 중..." -ForegroundColor Yellow
$requiredPackages = @("fastapi", "uvicorn", "pydantic", "structlog")
$missingPackages = @()

foreach ($package in $requiredPackages) {
    try {
        python -c "import $package" 2>$null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "✅ $package 설치됨" -ForegroundColor Green
        } else {
            $missingPackages += $package
        }
    } catch {
        $missingPackages += $package
    }
}

if ($missingPackages.Count -gt 0) {
    Write-Host "❌ 누락된 패키지: $($missingPackages -join ', ')" -ForegroundColor Red
    Write-Host "💡 설치 명령: pip install $($missingPackages -join ' ')" -ForegroundColor Yellow
    
    $install = Read-Host "자동으로 설치하시겠습니까? (y/n)"
    if ($install -eq "y" -or $install -eq "Y") {
        Write-Host "📦 패키지 설치 중..." -ForegroundColor Yellow
        pip install $missingPackages
        if ($LASTEXITCODE -ne 0) {
            Write-Host "❌ 패키지 설치 실패" -ForegroundColor Red
            exit 1
        }
        Write-Host "✅ 패키지 설치 완료" -ForegroundColor Green
    } else {
        Write-Host "❌ 필요한 패키지를 먼저 설치해주세요." -ForegroundColor Red
        exit 1
    }
}

# 프론트엔드 파일 존재 확인
Write-Host "📁 프론트엔드 파일 확인 중..." -ForegroundColor Yellow
$frontendFiles = @("frontend/index.html", "frontend/app.js", "frontend/server.py")
$missingFiles = @()

foreach ($file in $frontendFiles) {
    if (Test-Path $file) {
        Write-Host "✅ $file 존재" -ForegroundColor Green
    } else {
        $missingFiles += $file
    }
}

if ($missingFiles.Count -gt 0) {
    Write-Host "❌ 누락된 파일: $($missingFiles -join ', ')" -ForegroundColor Red
    Write-Host "💡 프론트엔드 파일들을 먼저 생성해주세요." -ForegroundColor Yellow
    exit 1
}

# 환경 변수 설정
Write-Host "🔧 환경 변수 설정 중..." -ForegroundColor Yellow
$env:ENVIRONMENT = "development"
$env:DEBUG = "true"
$env:UDP_HOST = "0.0.0.0"
$env:UDP_PORT = "8080"
$env:GOOGLE_CLOUD_PROJECT_ID = "test-project"
$env:OPENAI_API_KEY = "test-api-key"
$env:LOG_LEVEL = "INFO"

Write-Host "✅ 환경 변수 설정 완료" -ForegroundColor Green

# 프론트엔드 서버 시작
Write-Host "🌐 프론트엔드 서버 시작 중..." -ForegroundColor Yellow
Write-Host "🎨 웹 인터페이스: http://localhost:8000" -ForegroundColor Cyan
Write-Host "📚 API 문서: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "🧪 테스트 시나리오: http://localhost:8000" -ForegroundColor Cyan
Write-Host ""
Write-Host "⏹️  종료하려면 Ctrl+C를 누르세요." -ForegroundColor Yellow
Write-Host "=" * 60 -ForegroundColor Cyan

try {
    # FastAPI 서버 실행 (프론트엔드 포함)
    python -m uvicorn frontend.server:app --host 0.0.0.0 --port 8000 --reload
} catch {
    Write-Host "❌ 서버 시작 중 오류 발생: $_" -ForegroundColor Red
    Write-Host "💡 로그를 확인하고 설정을 점검해주세요." -ForegroundColor Yellow
    exit 1
} finally {
    Write-Host ""
    Write-Host "🛑 프론트엔드 서버를 종료합니다..." -ForegroundColor Yellow
    Write-Host "✅ 정상적으로 종료되었습니다." -ForegroundColor Green
}
