#!/usr/bin/env python3
"""음성 통화 봇 테스트 인터페이스 실행 스크립트."""

import subprocess
import sys
import time
import webbrowser
from pathlib import Path

def check_dependencies():
    """필요한 의존성 확인."""
    try:
        import fastapi
        import uvicorn
        print("✅ FastAPI 및 Uvicorn 설치됨")
        return True
    except ImportError:
        print("❌ FastAPI 또는 Uvicorn이 설치되지 않음")
        print("💡 설치 명령: pip install fastapi uvicorn")
        return False

def start_test_server():
    """테스트 서버 시작."""
    print("🚀 음성 통화 봇 테스트 인터페이스를 시작합니다...")
    print()
    
    # 의존성 확인
    if not check_dependencies():
        return False
    
    try:
        # 서버 시작
        print("📡 테스트 API 서버 시작 중...")
        print("🌐 웹 인터페이스: http://localhost:8000")
        print("📚 API 문서: http://localhost:8000/docs")
        print()
        print("⏹️  종료하려면 Ctrl+C를 누르세요.")
        print("=" * 60)
        
        # FastAPI 서버 실행
        subprocess.run([
            sys.executable, "-m", "uvicorn", 
            "frontend.server:app",
            "--host", "0.0.0.0",
            "--port", "8000",
            "--reload"
        ], cwd=Path(__file__).parent)
        
    except KeyboardInterrupt:
        print("\n🛑 테스트 서버를 종료합니다...")
        print("✅ 정상적으로 종료되었습니다.")
    except Exception as e:
        print(f"❌ 서버 시작 중 오류: {e}")
        return False
    
    return True

def open_browser():
    """브라우저에서 테스트 인터페이스 열기."""
    try:
        webbrowser.open("http://localhost:8000")
        print("🌐 브라우저에서 테스트 인터페이스를 열었습니다.")
    except Exception as e:
        print(f"⚠️  브라우저 열기 실패: {e}")
        print("💡 수동으로 http://localhost:8000 에 접속해주세요.")

def main():
    """메인 함수."""
    print("🎤 음성 통화 봇 테스트 인터페이스")
    print("=" * 50)
    
    # 서버 시작
    if start_test_server():
        print("🎉 테스트 인터페이스가 성공적으로 실행되었습니다!")
    else:
        print("❌ 테스트 인터페이스 실행에 실패했습니다.")
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
