"""
로깅 시스템 모듈
- 프로세스 로깅: 하루 단위 로그 파일
- 작업 로깅: 작업별 별도 파일
- 실시간 UDP 패킷 로깅: 10초 단위 집계
"""

import logging
import os
from datetime import datetime, timedelta
from pathlib import Path
import time
from typing import Dict, List, Optional
import threading
from collections import defaultdict

class LoggingSystem:
    """통합 로깅 시스템"""
    
    def __init__(self):
        self.logs_dir = Path("logs")
        self.process_logs_dir = self.logs_dir / "process"
        self.task_logs_dir = self.logs_dir / "tasks"
        
        # 디렉토리 생성
        self.process_logs_dir.mkdir(parents=True, exist_ok=True)
        self.task_logs_dir.mkdir(parents=True, exist_ok=True)
        
        # UDP 패킷 집계용
        self.udp_packet_buffer = []
        self.udp_buffer_lock = threading.Lock()
        self.udp_aggregation_interval = 10  # 10초
        self.last_udp_aggregation = time.time()
        
        # 통합 작업 추적
        self.current_task = None
        
        # 프로세스 로거 설정
        self._setup_process_logger()
        
        # UDP 집계 스레드 시작
        self._start_udp_aggregation_thread()
    
    def _setup_process_logger(self):
        """프로세스 로거 설정 (하루 단위)"""
        today = datetime.now().strftime("%Y-%m-%d")
        log_file = self.process_logs_dir / f"process_{today}.log"
        
        # 프로세스 로거
        self.process_logger = logging.getLogger("process")
        self.process_logger.setLevel(logging.INFO)
        
        # 기존 핸들러 제거
        for handler in self.process_logger.handlers[:]:
            self.process_logger.removeHandler(handler)
        
        # 파일 핸들러 추가
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # 포맷터 설정
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        
        self.process_logger.addHandler(file_handler)
    
    def _start_udp_aggregation_thread(self):
        """UDP 패킷 집계 스레드 시작"""
        def aggregate_udp_packets():
            while True:
                time.sleep(self.udp_aggregation_interval)
                self._aggregate_udp_packets()
        
        thread = threading.Thread(target=aggregate_udp_packets, daemon=True)
        thread.start()
    
    def _aggregate_udp_packets(self):
        """UDP 패킷 10초 단위 집계"""
        with self.udp_buffer_lock:
            if not self.udp_packet_buffer:
                return
            
            # 집계 정보 계산
            total_packets = len(self.udp_packet_buffer)
            total_size = sum(packet['size'] for packet in self.udp_packet_buffer)
            avg_size = total_size / total_packets if total_packets > 0 else 0
            
            # 집계 로그 출력
            print("=" * 60)
            print("📡 UDP 패킷 집계 (10초)")
            print(f"📊 총 패킷 수: {total_packets}개")
            print(f"📊 총 크기: {total_size:,} bytes ({total_size/1024:.2f} KB)")
            print(f"📊 평균 크기: {avg_size:.0f} bytes")
            print("=" * 60)
            
            # 프로세스 로그에 기록
            self.process_logger.info(
                f"UDP 패킷 집계 - 패킷수: {total_packets}, "
                f"총크기: {total_size} bytes, 평균크기: {avg_size:.0f} bytes"
            )
            
            # 버퍼 초기화
            self.udp_packet_buffer.clear()
    
    def log_udp_packet(self, packet_size: int, destination: str):
        """UDP 패킷 로깅 (버퍼에 추가)"""
        with self.udp_buffer_lock:
            self.udp_packet_buffer.append({
                'size': packet_size,
                'destination': destination,
                'timestamp': time.time()
            })
    
    def log_stt_result(self, text: str, confidence: float, audio_size: int):
        """STT 결과 로깅"""
        print("=" * 60)
        print("🎤 STT 변환 결과")
        print(f"📝 인식된 텍스트: \"{text}\"")
        print(f"📊 신뢰도: {confidence:.2f}")
        print(f"📊 오디오 크기: {audio_size:,} bytes")
        print("=" * 60)
        
        self.process_logger.info(
            f"STT 결과 - 텍스트: \"{text}\", 신뢰도: {confidence:.2f}, "
            f"오디오크기: {audio_size} bytes"
        )
    
    def log_tts_result(self, text: str, audio_size: int, voice_id: str):
        """TTS 결과 로깅"""
        print("=" * 60)
        print("🎵 TTS 변환 결과")
        print(f"📝 변환된 텍스트: \"{text}\"")
        print(f"📊 오디오 크기: {audio_size:,} bytes ({audio_size/1024:.2f} KB)")
        print(f"🎤 음성 ID: {voice_id}")
        print("=" * 60)
        
        self.process_logger.info(
            f"TTS 결과 - 텍스트: \"{text}\", 오디오크기: {audio_size} bytes, "
            f"음성ID: {voice_id}"
        )
    
    def log_ai_prompt(self, prompt: str, model: str, response: str = None):
        """AI 모델 프롬프트 로깅"""
        print("=" * 60)
        print("🤖 AI 모델 처리")
        print(f"📝 프롬프트: \"{prompt}\"")
        print(f"🤖 모델: {model}")
        if response:
            print(f"📝 응답: \"{response}\"")
        print("=" * 60)
        
        self.process_logger.info(
            f"AI 모델 - 프롬프트: \"{prompt}\", 모델: {model}, "
            f"응답: \"{response}\""
        )
    
    def create_task_logger(self, task_name: str) -> logging.Logger:
        """작업별 로거 생성"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = self.task_logs_dir / f"{task_name}_{timestamp}.log"
        
        # 작업 로거
        task_logger = logging.getLogger(f"task_{task_name}_{timestamp}")
        task_logger.setLevel(logging.INFO)
        
        # 파일 핸들러 추가
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(logging.INFO)
        
        # 포맷터 설정
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(formatter)
        
        task_logger.addHandler(file_handler)
        
        return task_logger
    
    def log_task_start(self, task_name: str, description: str = ""):
        """작업 시작 로깅"""
        task_logger = self.create_task_logger(task_name)
        start_time = time.time()
        
        task_logger.info(f"작업 시작: {task_name}")
        if description:
            task_logger.info(f"작업 설명: {description}")
        
        # 통합 작업 추적을 위한 상태 저장
        self.current_task = {
            'name': task_name,
            'logger': task_logger,
            'start_time': start_time,
            'steps': []
        }
        
        return task_logger, start_time
    
    def log_task_step(self, step_name: str, step_description: str = "", step_result: str = ""):
        """통합 작업의 단계별 로깅"""
        if not self.current_task:
            print("⚠️ 현재 진행 중인 작업이 없습니다.")
            return
        
        step_time = time.time()
        step_duration = step_time - self.current_task['start_time']
        
        step_info = {
            'name': step_name,
            'description': step_description,
            'result': step_result,
            'timestamp': step_time,
            'duration_from_start': step_duration
        }
        
        self.current_task['steps'].append(step_info)
        
        # 작업 로거에 단계 기록
        self.current_task['logger'].info(f"단계: {step_name}")
        if step_description:
            self.current_task['logger'].info(f"단계 설명: {step_description}")
        if step_result:
            self.current_task['logger'].info(f"단계 결과: {step_result}")
        self.current_task['logger'].info(f"단계 소요 시간: {step_duration:.2f}초")
        
        print("=" * 60)
        print(f"📋 작업 단계: {step_name}")
        if step_description:
            print(f"📝 설명: {step_description}")
        if step_result:
            print(f"📊 결과: {step_result}")
        print(f"⏱️ 누적 시간: {step_duration:.2f}초")
        print("=" * 60)
    
    def log_ai_interaction(self, prompt: str, response: str, model: str = "voice_bot"):
        """AI 질의응답 로깅"""
        if not self.current_task:
            print("⚠️ 현재 진행 중인 작업이 없습니다.")
            return
        
        # AI 상호작용을 단계로 기록
        self.log_task_step(
            step_name="AI_질의응답",
            step_description=f"프롬프트: {prompt[:100]}...",
            step_result=f"응답: {response[:100]}..."
        )
        
        # 상세 AI 로깅
        self.current_task['logger'].info(f"AI 프롬프트: {prompt}")
        self.current_task['logger'].info(f"AI 응답: {response}")
        self.current_task['logger'].info(f"AI 모델: {model}")
        
        # AI 상호작용 통계 로깅
        if hasattr(self, 'ai_interaction_count'):
            self.ai_interaction_count += 1
        else:
            self.ai_interaction_count = 1
        
        self.current_task['logger'].info(f"AI 상호작용 횟수: {self.ai_interaction_count}")
        
        # 프롬프트 길이 및 응답 길이 로깅
        prompt_length = len(prompt)
        response_length = len(response)
        self.current_task['logger'].info(f"프롬프트 길이: {prompt_length} 문자")
        self.current_task['logger'].info(f"응답 길이: {response_length} 문자")
        
        # 콘솔에 AI 상호작용 요약 출력
        print("=" * 60)
        print("🤖 AI 상호작용")
        print(f"📝 모델: {model}")
        print(f"📊 프롬프트 길이: {prompt_length} 문자")
        print(f"📊 응답 길이: {response_length} 문자")
        print(f"🔄 상호작용 횟수: {self.ai_interaction_count}")
        print("=" * 60)
    
    def log_task_end(self, task_logger: logging.Logger, start_time: float, 
                     task_name: str, result: str = "완료"):
        """작업 종료 로깅"""
        end_time = time.time()
        duration = end_time - start_time
        
        task_logger.info(f"작업 종료: {task_name}")
        task_logger.info(f"작업 결과: {result}")
        task_logger.info(f"총 소요 시간: {duration:.2f}초")
        
        # 통합 작업 단계 요약
        if self.current_task and self.current_task['steps']:
            task_logger.info("=== 작업 단계 요약 ===")
            for i, step in enumerate(self.current_task['steps'], 1):
                task_logger.info(f"단계 {i}: {step['name']} - {step['duration_from_start']:.2f}초")
        
        print("=" * 60)
        print(f"✅ 작업 완료: {task_name}")
        print(f"⏱️ 총 소요 시간: {duration:.2f}초")
        print(f"📝 결과: {result}")
        if self.current_task and self.current_task['steps']:
            print("📋 완료된 단계들:")
            for i, step in enumerate(self.current_task['steps'], 1):
                print(f"  {i}. {step['name']} ({step['duration_from_start']:.2f}초)")
        print("=" * 60)
        
        # 현재 작업 초기화
        self.current_task = None

# 전역 로깅 시스템 인스턴스
logging_system = LoggingSystem()
