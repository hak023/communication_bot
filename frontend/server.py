#!/usr/bin/env python3
"""음성 통화 봇 테스트 API 서버."""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import httpx
import os
import io
from dotenv import load_dotenv
# 로깅 시스템 import
try:
    from logging_system import logging_system
except ImportError:
    # 로깅 시스템이 없으면 기본 로깅 사용
    import logging
    logging_system = None

# 프로젝트 루트를 Python 경로에 추가
import sys
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ElevenLabs 설정
load_dotenv("elevenlabs_config.env")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")

# FastAPI 앱 생성
app = FastAPI(
    title="음성 통화 봇 테스트 API",
    description="음성 통화 봇의 테스트 시나리오를 실행하는 API 서버",
    version="1.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 정적 파일 서빙
app.mount("/static", StaticFiles(directory="."), name="static")

# JavaScript 파일 직접 서빙
@app.get("/app.js")
async def get_app_js():
    """JavaScript 파일 반환."""
    return FileResponse("frontend/app.js", media_type="application/javascript")

# 데이터 모델
class TestScenario(BaseModel):
    scenario_id: str
    name: str
    description: str
    input_text: str
    expected_response: str
    response_type: str
    mission_completed: bool

class TestRequest(BaseModel):
    scenario_id: str
    input_text: Optional[str] = None

class TestResult(BaseModel):
    step: str
    input: str
    output: str
    success: bool
    processing_time: int
    confidence: Optional[float] = None
    response_type: Optional[str] = None
    mission_completed: Optional[bool] = None
    details: str

class TestResponse(BaseModel):
    scenario_id: str
    results: List[TestResult]
    total_time: int
    success_rate: float
    timestamp: str

# 테스트 시나리오 데이터
TEST_SCENARIOS = {
    "positive": {
        "scenario_id": "positive",
        "name": "긍정 응답 시나리오",
        "description": "사용자가 '네, 주문하겠습니다'라고 응답하는 성공 케이스",
        "input_text": "네, 주문하겠습니다",
        "expected_response": "주문이 확인되었습니다. 감사합니다.",
        "response_type": "POSITIVE",
        "mission_completed": True
    },
    "negative": {
        "scenario_id": "negative", 
        "name": "부정 응답 시나리오",
        "description": "사용자가 '아니요, 취소하겠습니다'라고 응답하는 실패 케이스",
        "input_text": "아니요, 취소하겠습니다",
        "expected_response": "주문이 취소되었습니다.",
        "response_type": "NEGATIVE",
        "mission_completed": True
    },
    "unclear": {
        "scenario_id": "unclear",
        "name": "애매한 응답 시나리오", 
        "description": "사용자가 '음... 잘 모르겠어요'라고 애매하게 응답하는 케이스",
        "input_text": "음... 잘 모르겠어요",
        "expected_response": "죄송합니다. 명확하지 않은 답변인 것 같습니다. 네 또는 아니요로 답변해주시겠어요?",
        "response_type": "UNCLEAR",
        "mission_completed": False
    }
}

# 루트 엔드포인트
@app.get("/", response_class=HTMLResponse)
async def root():
    """메인 페이지 반환."""
    return FileResponse("frontend/index_fixed.html")

# API 엔드포인트들
@app.get("/api/scenarios")
async def get_scenarios():
    """사용 가능한 테스트 시나리오 목록 반환."""
    return {"scenarios": list(TEST_SCENARIOS.values())}

@app.get("/api/scenarios/{scenario_id}")
async def get_scenario(scenario_id: str):
    """특정 시나리오 정보 반환."""
    if scenario_id not in TEST_SCENARIOS:
        raise HTTPException(status_code=404, detail="시나리오를 찾을 수 없습니다")
    
    return TEST_SCENARIOS[scenario_id]

@app.post("/api/test/run")
async def run_test(request: TestRequest):
    """테스트 시나리오 실행."""
    if request.scenario_id not in TEST_SCENARIOS:
        raise HTTPException(status_code=404, detail="시나리오를 찾을 수 없습니다")
    
    scenario = TEST_SCENARIOS[request.scenario_id]
    logger.info(f"테스트 실행 시작: {scenario['name']}")
    
    try:
        # 테스트 실행 시뮬레이션
        results = await simulate_voice_bot_test(scenario)
        
        # 응답 생성
        total_time = sum(result.processing_time for result in results)
        success_count = sum(1 for result in results if result.success)
        success_rate = (success_count / len(results)) * 100 if results else 0
        
        response = TestResponse(
            scenario_id=request.scenario_id,
            results=results,
            total_time=total_time,
            success_rate=success_rate,
            timestamp=datetime.now().isoformat()
        )
        
        logger.info(f"테스트 완료: {scenario['name']} - 성공률 {success_rate:.1f}%")
        return response
        
    except Exception as e:
        logger.error(f"테스트 실행 중 오류: {e}")
        raise HTTPException(status_code=500, detail=f"테스트 실행 실패: {str(e)}")

@app.get("/api/health")
async def health_check():
    """헬스 체크 엔드포인트."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }

# 테스트 시뮬레이션 함수들
async def simulate_voice_bot_test(scenario: Dict) -> List[TestResult]:
    """음성 통화 봇 테스트 시뮬레이션."""
    results = []
    
    # 1. STT 처리 시뮬레이션
    stt_result = await simulate_stt_processing(scenario["input_text"])
    results.append(stt_result)
    
    # 2. AI 처리 시뮬레이션
    ai_result = await simulate_ai_processing(scenario["input_text"], scenario)
    results.append(ai_result)
    
    # 3. TTS 처리 시뮬레이션
    tts_result = await simulate_tts_processing(scenario["expected_response"])
    results.append(tts_result)
    
    return results

async def simulate_stt_processing(input_text: str) -> TestResult:
    """STT 처리 시뮬레이션."""
    start_time = datetime.now()
    
    # STT 처리 시뮬레이션 (1-2초)
    await asyncio.sleep(1.5)
    
    processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
    confidence = 0.95 + (0.04 * (hash(input_text) % 100) / 100)  # 95-99%
    
    return TestResult(
        step="STT (음성 인식)",
        input=input_text,
        output=input_text,
        success=True,
        processing_time=processing_time,
        confidence=confidence,
        details=f"정확도: {confidence:.1%}, 처리시간: {processing_time}ms"
    )

async def simulate_ai_processing(input_text: str, scenario: Dict) -> TestResult:
    """AI 처리 시뮬레이션."""
    start_time = datetime.now()
    
    # AI 처리 시뮬레이션 (2-3초)
    await asyncio.sleep(2.5)
    
    processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
    
    return TestResult(
        step="AI (응답 생성)",
        input=input_text,
        output=scenario["expected_response"],
        success=True,
        processing_time=processing_time,
        response_type=scenario["response_type"],
        mission_completed=scenario["mission_completed"],
        details=f"응답 유형: {scenario['response_type']}, 미션 완료: {'예' if scenario['mission_completed'] else '아니오'}"
    )

async def simulate_tts_processing(response_text: str) -> TestResult:
    """TTS 처리 시뮬레이션."""
    start_time = datetime.now()
    
    # TTS 처리 시뮬레이션 (1초)
    await asyncio.sleep(1.0)
    
    processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
    
    return TestResult(
        step="TTS (음성 합성)",
        input=response_text,
        output="음성 오디오 생성됨",
        success=True,
        processing_time=processing_time,
        details=f"음성 품질: 우수, 처리시간: {processing_time}ms"
    )

# ElevenLabs TTS API 엔드포인트
class TTSRequest(BaseModel):
    text: str
    voice_id: str = "21m00Tcm4TlvDq8ikWAM"  # Rachel (Female voice)
    model_id: str = "eleven_multilingual_v2"

@app.post("/api/elevenlabs/tts")
async def elevenlabs_tts(request: TTSRequest):
    """ElevenLabs TTS API 엔드포인트."""
    # 작업 시작 로깅
    if logging_system:
        task_logger, start_time = logging_system.log_task_start("TTS_CONVERSION", "텍스트를 오디오로 변환")
    else:
        task_logger = None
        start_time = time.time()
    
    if not ELEVENLABS_API_KEY:
        if task_logger:
            task_logger.error("ElevenLabs API 키가 설정되지 않았습니다")
        raise HTTPException(status_code=500, detail="ElevenLabs API key not configured")
    
    try:
        if task_logger:
            task_logger.info(f"TTS 변환 요청 - 텍스트: \"{request.text}\", 음성ID: {request.voice_id}")
        
        async with httpx.AsyncClient() as client:
            # ElevenLabs API 요청
            response = await client.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{request.voice_id}",
                headers={
                    "xi-api-key": ELEVENLABS_API_KEY,
                    "Content-Type": "application/json"
                },
                json={
                    "text": request.text,
                    "model_id": request.model_id,
                    "voice_settings": {
                        "stability": 0.5,
                        "similarity_boost": 0.5
                    }
                },
                params={"output_format": "mp3_44100_128"}
            )
            
            if task_logger:
                task_logger.info(f"TTS API 응답 상태: {response.status_code}")
            
            if response.status_code != 200:
                error_text = response.text
                if task_logger:
                    task_logger.error(f"TTS API 오류: {response.status_code} - {error_text}")
                if logging_system and task_logger:
                    logging_system.log_task_end(task_logger, start_time, "TTS_CONVERSION", f"실패: {error_text}")
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"ElevenLabs API error: {error_text}"
                )
            
            # TTS 결과 로깅
            audio_size = len(response.content)
            if logging_system:
                logging_system.log_tts_result(request.text, audio_size, request.voice_id)
            
            if task_logger:
                task_logger.info(f"TTS 변환 성공 - 오디오 크기: {audio_size} bytes")
            
            # 작업 완료 로깅
            if logging_system and task_logger:
                logging_system.log_task_end(task_logger, start_time, "TTS_CONVERSION", f"오디오 크기: {audio_size} bytes")
            
            # 오디오 데이터 반환
            return StreamingResponse(
                io.BytesIO(response.content),
                media_type="audio/mpeg",
                headers={"Content-Disposition": "inline; filename=speech.mp3"}
            )
            
    except Exception as e:
        if task_logger:
            task_logger.error(f"TTS 변환 오류: {e}")
        if logging_system and task_logger:
            logging_system.log_task_end(task_logger, start_time, "TTS_CONVERSION", f"오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {str(e)}")

# UDP 전송 API 엔드포인트
@app.post("/api/udp/send-audio")
async def send_audio_to_udp(request: Request):
    """마이크로 녹음된 오디오를 UDP 패킷으로 전송."""
    # 작업 시작 로깅
    if logging_system:
        task_logger, start_time = logging_system.log_task_start("UDP_SEND", "오디오를 UDP 패킷으로 전송")
    else:
        task_logger = None
        start_time = time.time()
    
    try:
        # 요청 바디에서 오디오 데이터 읽기
        audio_data = await request.body()
        audio_size = len(audio_data)
        
        if task_logger:
            task_logger.info(f"UDP 전송 요청 - 오디오 크기: {audio_size} bytes")
        
        # UDP 서버 주소 (실제 음성 봇 서버)
        udp_host = "127.0.0.1"
        udp_port = 8080
        
        # UDP 소켓 생성 및 전송 (청크 단위로 분할)
        import socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        
        try:
            # 오디오 데이터를 청크로 분할 (최대 8KB씩)
            chunk_size = 8192
            total_chunks = (len(audio_data) + chunk_size - 1) // chunk_size
            
            if task_logger:
                task_logger.info(f"UDP 전송 시작 - 총 {total_chunks}개 청크, 청크 크기: {chunk_size} bytes")
            
            for i in range(0, len(audio_data), chunk_size):
                chunk = audio_data[i:i + chunk_size]
                chunk_id = i // chunk_size
                
                # 청크 헤더 추가 (청크 ID + 총 청크 수)
                header = f"{chunk_id:04d}{total_chunks:04d}".encode('utf-8')
                packet = header + chunk
                
                sock.sendto(packet, (udp_host, udp_port))
                
                # UDP 패킷 로깅 (10초 단위 집계용)
                if logging_system:
                    logging_system.log_udp_packet(len(packet), f"{udp_host}:{udp_port}")
                
                if task_logger:
                    task_logger.info(f"청크 {chunk_id + 1}/{total_chunks} 전송 완료 - 크기: {len(chunk)} bytes")
            
            if task_logger:
                task_logger.info(f"UDP 패킷 전송 완료 - {udp_host}:{udp_port}")
            
            # 작업 완료 로깅
            if logging_system and task_logger:
                logging_system.log_task_end(task_logger, start_time, "UDP_SEND", f"총 {total_chunks}개 청크 전송")
            
            return {
                "status": "success",
                "message": "오디오가 UDP 패킷으로 전송되었습니다",
                "packet_size": len(audio_data),
                "chunks": total_chunks,
                "destination": f"{udp_host}:{udp_port}"
            }
            
        finally:
            sock.close()
            
    except Exception as e:
        if task_logger:
            task_logger.error(f"UDP 전송 오류: {e}")
        if logging_system and task_logger:
            logging_system.log_task_end(task_logger, start_time, "UDP_SEND", f"오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"UDP 전송 실패: {str(e)}")

@app.post("/api/elevenlabs/stt")
async def elevenlabs_stt(request: Request):
    """오디오를 STT로 변환."""
    # 작업 시작 로깅
    if logging_system:
        task_logger, start_time = logging_system.log_task_start("STT_CONVERSION", "오디오를 텍스트로 변환")
    else:
        task_logger = None
        start_time = time.time()
    
    try:
        # 요청 바디에서 오디오 데이터 읽기
        audio_data = await request.body()
        audio_size = len(audio_data)
        
        if task_logger:
            task_logger.info(f"STT 변환 요청 - 오디오 크기: {audio_size} bytes")
        
        if not ELEVENLABS_API_KEY:
            if task_logger:
                task_logger.error("ElevenLabs API 키가 설정되지 않았습니다")
            raise HTTPException(status_code=500, detail="ElevenLabs API 키가 설정되지 않았습니다")
        
        # ElevenLabs STT API 호출 (JSON 형태로 요청)
        import base64
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        
        task_logger.info("ElevenLabs STT API 호출 시작")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.elevenlabs.io/v1/speech-to-text",
                headers={
                    "xi-api-key": ELEVENLABS_API_KEY,
                    "Content-Type": "application/json"
                },
                json={
                    "audio": audio_base64,
                    "model_id": "whisper-1"
                },
                timeout=30.0
            )
            
            if task_logger:
                task_logger.info(f"STT API 응답 상태: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                transcribed_text = result.get('text', '')
                confidence = result.get('confidence', 0.0)
                
                # STT 결과 로깅
                if logging_system:
                    logging_system.log_stt_result(transcribed_text, confidence, audio_size)
                
                if task_logger:
                    task_logger.info(f"STT 변환 성공 - 텍스트: \"{transcribed_text}\", 신뢰도: {confidence:.2f}")
                
                # 작업 완료 로깅
                if logging_system and task_logger:
                    logging_system.log_task_end(task_logger, start_time, "STT_CONVERSION", f"텍스트: \"{transcribed_text}\"")
                
                return {
                    "status": "success",
                    "text": transcribed_text,
                    "confidence": confidence
                }
            else:
                error_text = response.text
                if task_logger:
                    task_logger.error(f"STT API 오류: {response.status_code} - {error_text}")
                if logging_system and task_logger:
                    logging_system.log_task_end(task_logger, start_time, "STT_CONVERSION", f"실패: {error_text}")
                raise HTTPException(status_code=response.status_code, detail=f"STT 변환 실패: {error_text}")
                
    except Exception as e:
        if task_logger:
            task_logger.error(f"STT 변환 오류: {e}")
        if logging_system and task_logger:
            logging_system.log_task_end(task_logger, start_time, "STT_CONVERSION", f"오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"STT 변환 실패: {str(e)}")

# 봇 응답 저장소 (실제로는 데이터베이스나 Redis 사용)
bot_responses = {}

@app.get("/api/udp/receive-audio")
async def receive_udp_audio():
    """UDP로부터 받은 오디오 응답을 반환."""
    # 통합 작업 시작 로깅 (전체 음성 대화 처리)
    if logging_system:
        task_logger, start_time = logging_system.log_task_start("VOICE_CONVERSATION", "전체 음성 대화 처리 (통화시작→미션수행→사용자응답)")
    else:
        task_logger = None
        start_time = time.time()
    
    try:
        if task_logger:
            task_logger.info("UDP 오디오 응답 요청")
        
        # 실제 UDP 패킷 수신 시뮬레이션
        # TODO: 실제 UDP 서버에서 패킷을 받아서 처리해야 함
        
        # 1단계: 통화 시작 처리
        if logging_system:
            logging_system.log_task_step(
                step_name="통화시작처리",
                step_description="사용자 인사말 처리 및 봇 인사말 생성",
                step_result="봇 인사말: '안녕하세요. 저는 AI 통화비서입니다.'"
            )
        
        # 2단계: 미션 수행
        if logging_system:
            logging_system.log_task_step(
                step_name="미션수행",
                step_description="미션 멘트 전달",
                step_result="미션 멘트: '아메리카노가 현재 품절이라서 콜드브루로 변경하려고 합니다. 괜찮으실까요?'"
            )
        
        # 3단계: 사용자 응답 처리
        # 실제 AI 모델 시뮬레이션 (사용자 응답에 따른 동적 처리)
        user_responses = [
            "여보세요",
            "네, 변경해주세요",
            "좋습니다",
            "괜찮습니다"
        ]
        
        # 랜덤하게 사용자 응답 선택 (실제로는 UDP에서 받은 STT 결과 사용)
        import random
        user_input = random.choice(user_responses)
        
        # 사용자 응답에 따른 AI 응답 생성
        if "네" in user_input or "좋" in user_input or "괜찮" in user_input:
            ai_response = "네, 콜드브루로 변경해드리겠습니다. 감사합니다. (통화 종료)"
            mission_completed = True
        elif "아니" in user_input or "싫" in user_input:
            ai_response = "네, 주문을 취소해드리겠습니다. 감사합니다. (통화 종료)"
            mission_completed = True
        else:
            ai_response = "죄송합니다. 명확하지 않은 답변인 것 같습니다. 콜드브루로 변경하시겠어요, 아니면 주문을 취소하시겠어요?"
            mission_completed = False
        
        ai_prompt = f"""
사용자 입력: "{user_input}"

미션 정보:
- 제목: 메뉴 변경 안내 미션
- 설명: 아메리카노 품절로 인한 콜드브루 변경 제안 미션입니다.
- 예상 응답: 고객이 메뉴 변경에 대한 승인 또는 거절 응답

사용자의 응답을 분석하고 다음 JSON 형식으로 답변해주세요:
{{
    "response": "사용자에게 전달할 응답 메시지",
    "mission_completed": true/false,
    "response_type": "POSITIVE/NEGATIVE/UNCLEAR/CONTINUE",
    "confidence": 0.0-1.0
}}
"""
        
        # AI 모델 프롬프트 로깅 (시뮬레이션)
        if logging_system:
            logging_system.log_ai_interaction(
                prompt=ai_prompt,
                response=ai_response,
                model="voice_bot_simulation"
            )
        
        bot_response = ai_response
        
        if logging_system:
            logging_system.log_task_step(
                step_name="사용자응답처리",
                step_description="사용자 응답 분석 및 최종 응답 생성",
                step_result=f"최종 응답: '{bot_response}'"
            )
        
        if task_logger:
            task_logger.info(f"봇 응답 생성 완료 - 텍스트: \"{bot_response}\"")
        
        # 작업 완료 로깅
        if logging_system and task_logger:
            logging_system.log_task_end(task_logger, start_time, "VOICE_CONVERSATION", f"전체 대화 완료: \"{bot_response}\"")
        
        return {
            "status": "success",
            "message": "UDP 오디오 응답을 받았습니다",
            "audio_available": True,
            "bot_response": bot_response,
            "mission_completed": mission_completed
        }
        
    except Exception as e:
        if task_logger:
            task_logger.error(f"UDP 오디오 수신 오류: {e}")
        if logging_system and task_logger:
            logging_system.log_task_end(task_logger, start_time, "VOICE_CONVERSATION", f"오류: {str(e)}")
        raise HTTPException(status_code=500, detail=f"UDP 오디오 수신 실패: {str(e)}")

# 서버 시작
if __name__ == "__main__":
    import uvicorn
    
    print("🚀 음성 통화 봇 테스트 서버 시작 중...")
    print("📡 API 서버: http://localhost:8000")
    print("🌐 웹 인터페이스: http://localhost:8000")
    print("📚 API 문서: http://localhost:8000/docs")
    print()
    
    uvicorn.run(
        "server:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
