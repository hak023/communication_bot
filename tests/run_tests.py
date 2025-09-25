#!/usr/bin/env python3
"""음성 통화 봇 테스트 실행 스크립트."""

import asyncio
import sys
import subprocess
from pathlib import Path
import time


class TestRunner:
    """테스트 실행기 클래스."""
    
    def __init__(self):
        """테스트 실행기 초기화."""
        self.test_dir = Path(__file__).parent
        self.src_dir = self.test_dir.parent / "src"
        self.config_dir = self.test_dir.parent / "config"
        self.results = {
            "unit_tests": {"passed": 0, "failed": 0, "total": 0},
            "integration_tests": {"passed": 0, "failed": 0, "total": 0},
            "overall": {"passed": 0, "failed": 0, "total": 0}
        }
    
    def print_header(self, title: str):
        """테스트 헤더 출력."""
        print(f"\n{'='*60}")
        print(f"🧪 {title}")
        print(f"{'='*60}")
    
    def print_test_result(self, test_name: str, success: bool, duration: float = 0.0):
        """테스트 결과 출력."""
        status = "✅ 통과" if success else "❌ 실패"
        duration_str = f" ({duration:.2f}초)" if duration > 0 else ""
        print(f"  {status} {test_name}{duration_str}")
    
    def run_unit_tests(self) -> bool:
        """단위 테스트 실행."""
        self.print_header("단위 테스트 실행")
        
        try:
            start_time = time.time()
            
            # pytest로 단위 테스트 실행
            result = subprocess.run([
                sys.executable, "-m", "pytest", 
                str(self.test_dir / "test_voice_bot_unit.py"),
                "-v", "--tb=short", "--no-header"
            ], capture_output=True, text=True, cwd=self.test_dir.parent)
            
            duration = time.time() - start_time
            
            # 결과 파싱
            output_lines = result.stdout.split('\n')
            passed = sum(1 for line in output_lines if "PASSED" in line)
            failed = sum(1 for line in output_lines if "FAILED" in line)
            total = passed + failed
            
            self.results["unit_tests"]["passed"] = passed
            self.results["unit_tests"]["failed"] = failed
            self.results["unit_tests"]["total"] = total
            
            print(f"📊 단위 테스트 결과: {passed}/{total} 통과 ({passed/total*100:.1f}%)")
            print(f"⏱️  실행 시간: {duration:.2f}초")
            
            if result.returncode != 0:
                print(f"❌ 단위 테스트 실패")
                if result.stderr:
                    print(f"에러: {result.stderr}")
                return False
            
            return True
            
        except Exception as e:
            print(f"❌ 단위 테스트 실행 중 오류: {e}")
            return False
    
    def run_integration_tests(self) -> bool:
        """통합 테스트 실행."""
        self.print_header("통합 테스트 실행")
        
        try:
            start_time = time.time()
            
            # pytest로 통합 테스트 실행
            result = subprocess.run([
                sys.executable, "-m", "pytest",
                str(self.test_dir / "test_voice_bot_integration.py"),
                "-v", "--tb=short", "--no-header"
            ], capture_output=True, text=True, cwd=self.test_dir.parent)
            
            duration = time.time() - start_time
            
            # 결과 파싱
            output_lines = result.stdout.split('\n')
            passed = sum(1 for line in output_lines if "PASSED" in line)
            failed = sum(1 for line in output_lines if "FAILED" in line)
            total = passed + failed
            
            self.results["integration_tests"]["passed"] = passed
            self.results["integration_tests"]["failed"] = failed
            self.results["integration_tests"]["total"] = total
            
            print(f"📊 통합 테스트 결과: {passed}/{total} 통과 ({passed/total*100:.1f}%)")
            print(f"⏱️  실행 시간: {duration:.2f}초")
            
            if result.returncode != 0:
                print(f"❌ 통합 테스트 실패")
                if result.stderr:
                    print(f"에러: {result.stderr}")
                return False
            
            return True
            
        except Exception as e:
            print(f"❌ 통합 테스트 실행 중 오류: {e}")
            return False
    
    def run_manual_tests(self) -> bool:
        """수동 테스트 실행."""
        self.print_header("수동 테스트 실행")
        
        test_scenarios = [
            "환경 설정 확인",
            "설정 파일 검증",
            "미션 파일 검증",
            "의존성 확인",
            "코드 품질 검사"
        ]
        
        passed = 0
        total = len(test_scenarios)
        
        for i, scenario in enumerate(test_scenarios, 1):
            try:
                # 실제 테스트 로직
                if scenario == "환경 설정 확인":
                    success = self._check_environment()
                elif scenario == "설정 파일 검증":
                    success = self._check_config_files()
                elif scenario == "미션 파일 검증":
                    success = self._check_mission_files()
                elif scenario == "의존성 확인":
                    success = self._check_dependencies()
                elif scenario == "코드 품질 검사":
                    success = self._check_code_quality()
                else:
                    success = True
                
                self.print_test_result(f"{i:2d}. {scenario}", success)
                if success:
                    passed += 1
                    
            except Exception as e:
                self.print_test_result(f"{i:2d}. {scenario}", False)
                print(f"    에러: {e}")
        
        print(f"\n📊 수동 테스트 결과: {passed}/{total} 통과 ({passed/total*100:.1f}%)")
        return passed == total
    
    def _check_environment(self) -> bool:
        """환경 설정 확인."""
        try:
            # Python 버전 확인
            import sys
            if sys.version_info < (3, 11):
                print("    Python 3.11 이상이 필요합니다.")
                return False
            
            # 필수 모듈 확인
            required_modules = [
                "asyncio", "json", "pathlib", "pytest",
                "pydantic", "structlog", "httpx"
            ]
            
            for module in required_modules:
                try:
                    __import__(module)
                except ImportError:
                    print(f"    필수 모듈 '{module}'이 설치되지 않았습니다.")
                    return False
            
            return True
            
        except Exception as e:
            print(f"    환경 확인 중 오류: {e}")
            return False
    
    def _check_config_files(self) -> bool:
        """설정 파일 검증."""
        try:
            config_file = self.config_dir / "config.yaml"
            if not config_file.exists():
                print("    config.yaml 파일이 없습니다.")
                return False
            
            # YAML 파일 읽기 테스트
            import yaml
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            required_sections = ["udp", "google_cloud", "openai", "audio", "logging"]
            for section in required_sections:
                if section not in config:
                    print(f"    설정 파일에 '{section}' 섹션이 없습니다.")
                    return False
            
            return True
            
        except Exception as e:
            print(f"    설정 파일 검증 중 오류: {e}")
            return False
    
    def _check_mission_files(self) -> bool:
        """미션 파일 검증."""
        try:
            mission_file = self.config_dir / "mission.json"
            if not mission_file.exists():
                print("    mission.json 파일이 없습니다.")
                return False
            
            # JSON 파일 읽기 테스트
            import json
            with open(mission_file, 'r', encoding='utf-8') as f:
                mission = json.load(f)
            
            required_fields = [
                "mission_id", "title", "description", "expected_response",
                "success_message", "failure_message", "keywords", "negative_keywords"
            ]
            
            for field in required_fields:
                if field not in mission:
                    print(f"    미션 파일에 '{field}' 필드가 없습니다.")
                    return False
            
            return True
            
        except Exception as e:
            print(f"    미션 파일 검증 중 오류: {e}")
            return False
    
    def _check_dependencies(self) -> bool:
        """의존성 확인."""
        try:
            requirements_file = self.test_dir.parent / "requirements.txt"
            if not requirements_file.exists():
                print("    requirements.txt 파일이 없습니다.")
                return False
            
            # requirements.txt 읽기
            with open(requirements_file, 'r', encoding='utf-8') as f:
                requirements = f.read().strip().split('\n')
            
            # 필수 패키지 확인
            essential_packages = [
                "fastapi", "uvicorn", "asyncio-dgram", "httpx",
                "pydub", "numpy", "google-cloud-speech", "google-cloud-texttospeech",
                "openai", "pydantic", "structlog", "pytest"
            ]
            
            for package in essential_packages:
                if not any(package in req for req in requirements):
                    print(f"    필수 패키지 '{package}'이 requirements.txt에 없습니다.")
                    return False
            
            return True
            
        except Exception as e:
            print(f"    의존성 확인 중 오류: {e}")
            return False
    
    def _check_code_quality(self) -> bool:
        """코드 품질 검사."""
        try:
            # 기본적인 코드 품질 검사
            src_files = list(self.src_dir.rglob("*.py"))
            
            if not src_files:
                print("    src 디렉토리에 Python 파일이 없습니다.")
                return False
            
            # 각 파일의 기본 검사
            for file_path in src_files:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 기본적인 문법 검사
                if "import" not in content:
                    print(f"    {file_path.name}에 import 문이 없습니다.")
                    return False
                
                # 타입 힌트 확인 (기본적인)
                if "def " in content and "->" not in content:
                    print(f"    {file_path.name}에 타입 힌트가 부족할 수 있습니다.")
                    # 경고만 출력하고 계속 진행
            
            return True
            
        except Exception as e:
            print(f"    코드 품질 검사 중 오류: {e}")
            return False
    
    def print_summary(self):
        """테스트 결과 요약 출력."""
        self.print_header("테스트 결과 요약")
        
        # 전체 결과 계산
        total_passed = (self.results["unit_tests"]["passed"] + 
                       self.results["integration_tests"]["passed"])
        total_failed = (self.results["unit_tests"]["failed"] + 
                       self.results["integration_tests"]["failed"])
        total_tests = total_passed + total_failed
        
        self.results["overall"]["passed"] = total_passed
        self.results["overall"]["failed"] = total_failed
        self.results["overall"]["total"] = total_tests
        
        print(f"📊 전체 테스트 결과:")
        print(f"  단위 테스트: {self.results['unit_tests']['passed']}/{self.results['unit_tests']['total']} 통과")
        print(f"  통합 테스트: {self.results['integration_tests']['passed']}/{self.results['integration_tests']['total']} 통과")
        print(f"  전체: {total_passed}/{total_tests} 통과 ({total_passed/total_tests*100:.1f}%)")
        
        if total_failed == 0:
            print("\n🎉 모든 테스트가 성공적으로 완료되었습니다!")
            print("✅ 음성 통화 봇이 정상적으로 동작할 준비가 되었습니다.")
        else:
            print(f"\n⚠️  {total_failed}개의 테스트가 실패했습니다.")
            print("❌ 일부 기능에 문제가 있을 수 있습니다. 로그를 확인해주세요.")
    
    def run_all_tests(self):
        """모든 테스트 실행."""
        print("🚀 음성 통화 봇 테스트 시작...")
        print(f"📁 테스트 디렉토리: {self.test_dir}")
        print(f"📁 소스 디렉토리: {self.src_dir}")
        
        # 테스트 실행
        unit_success = self.run_unit_tests()
        integration_success = self.run_integration_tests()
        manual_success = self.run_manual_tests()
        
        # 결과 요약
        self.print_summary()
        
        # 종료 코드
        if unit_success and integration_success and manual_success:
            print("\n🎯 모든 테스트가 성공적으로 완료되었습니다!")
            return 0
        else:
            print("\n❌ 일부 테스트가 실패했습니다.")
            return 1


def main():
    """메인 함수."""
    runner = TestRunner()
    exit_code = runner.run_all_tests()
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
