"""Test ElevenLabs API through the server."""

import asyncio
import httpx
import json


async def test_elevenlabs_api():
    """Test ElevenLabs TTS API through the server."""
    print("🔗 ElevenLabs TTS API 테스트 시작...")
    
    try:
        async with httpx.AsyncClient() as client:
            # Test TTS API
            test_data = {
                "text": "안녕하세요. ElevenLabs TTS 테스트입니다.",
                "voice_id": "21m00Tcm4TlvDq8ikWAM",
                "model_id": "eleven_multilingual_v2"
            }
            
            print(f"📝 테스트 텍스트: {test_data['text']}")
            
            response = await client.post(
                "http://localhost:8000/api/elevenlabs/tts",
                json=test_data,
                timeout=30.0
            )
            
            if response.status_code == 200:
                # Save audio file
                with open("test_elevenlabs_api.mp3", "wb") as f:
                    f.write(response.content)
                
                print(f"✅ TTS API 성공! 오디오 크기: {len(response.content)} bytes")
                print("💾 오디오 파일 저장: test_elevenlabs_api.mp3")
                return True
            else:
                print(f"❌ TTS API 실패: {response.status_code} - {response.text}")
                return False
                
    except Exception as e:
        print(f"❌ 테스트 중 오류: {e}")
        return False


async def main():
    """Main test function."""
    success = await test_elevenlabs_api()
    
    if success:
        print("\n🎉 ElevenLabs TTS API가 정상적으로 작동합니다!")
        print("🚀 이제 프론트엔드에서 고품질 TTS를 사용할 수 있습니다.")
    else:
        print("\n❌ ElevenLabs TTS API 테스트 실패")
        print("💡 서버와 API 키를 확인해주세요.")


if __name__ == "__main__":
    asyncio.run(main())
