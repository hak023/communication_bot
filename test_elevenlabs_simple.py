"""Simple test script for ElevenLabs API integration."""

import asyncio
import httpx
import os
from dotenv import load_dotenv


async def test_elevenlabs_api():
    """Test ElevenLabs API connection and TTS."""
    print("🔗 ElevenLabs API 테스트 시작...")
    
    # Load environment variables
    load_dotenv("elevenlabs_config.env")
    
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        print("❌ ELEVENLABS_API_KEY not found")
        return False
    
    try:
        # Initialize HTTP client
        async with httpx.AsyncClient(
            base_url="https://api.elevenlabs.io/v1",
            headers={
                "xi-api-key": api_key,
                "Content-Type": "application/json"
            }
        ) as client:
            
            # Test 1: Get user info
            print("1️⃣ 사용자 정보 확인...")
            response = await client.get("/user")
            if response.status_code == 200:
                user_data = response.json()
                print(f"✅ 사용자: {user_data.get('first_name', 'Unknown')}")
            else:
                print(f"❌ 사용자 정보 조회 실패: {response.status_code}")
                return False
            
            # Test 2: Get available voices
            print("2️⃣ 사용 가능한 음성 확인...")
            response = await client.get("/voices")
            if response.status_code == 200:
                voices_data = response.json()
                voices = voices_data.get("voices", [])
                print(f"✅ 사용 가능한 음성: {len(voices)}개")
                for i, voice in enumerate(voices[:3]):  # Show first 3 voices
                    print(f"   - {voice.get('name', 'Unknown')} (ID: {voice.get('voice_id', 'Unknown')})")
            else:
                print(f"❌ 음성 목록 조회 실패: {response.status_code}")
                return False
            
            # Test 3: TTS synthesis
            print("3️⃣ TTS 합성 테스트...")
            test_text = "안녕하세요. ElevenLabs TTS 테스트입니다."
            print(f"📝 테스트 텍스트: {test_text}")
            
            request_data = {
                "text": test_text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.5
                }
            }
            
            # Use the first available voice
            voice_id = voices[0].get("voice_id") if voices else "sf8Bpb1IU97NI9BHSMRf"
            
            response = await client.post(
                f"/text-to-speech/{voice_id}",
                json=request_data,
                params={"output_format": "mp3_44100_128"}
            )
            
            if response.status_code == 200:
                audio_bytes = response.content
                print(f"✅ TTS 합성 성공! 오디오 크기: {len(audio_bytes)} bytes")
                
                # Save audio file
                with open("test_output.mp3", "wb") as f:
                    f.write(audio_bytes)
                print("💾 오디오 파일 저장: test_output.mp3")
                
            else:
                print(f"❌ TTS 합성 실패: {response.status_code} - {response.text}")
                return False
            
            print("\n🎉 모든 테스트가 성공적으로 완료되었습니다!")
            print("💡 ElevenLabs API가 정상적으로 작동합니다.")
            return True
            
    except Exception as e:
        print(f"❌ 테스트 중 오류 발생: {e}")
        return False


async def main():
    """Main test function."""
    success = await test_elevenlabs_api()
    
    if success:
        print("\n✅ ElevenLabs 통합 준비 완료!")
        print("🚀 이제 음성 봇에서 고품질 STT/TTS를 사용할 수 있습니다.")
    else:
        print("\n❌ ElevenLabs 통합 실패")
        print("💡 API 키와 네트워크 연결을 확인해주세요.")


if __name__ == "__main__":
    asyncio.run(main())
