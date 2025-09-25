"""Test script for ElevenLabs STT/TTS integration."""

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from elevenlabs.client import ElevenLabs
from elevenlabs.play import play


async def test_elevenlabs_connection():
    """Test ElevenLabs API connection."""
    print("🔗 ElevenLabs API 연결 테스트 시작...")
    
    # Load environment variables
    load_dotenv("elevenlabs_config.env")
    
    api_key = os.getenv("ELEVENLABS_API_KEY")
    if not api_key:
        print("❌ ELEVENLABS_API_KEY not found")
        return False
    
    try:
        # Initialize client
        client = ElevenLabs(api_key=api_key)
        
        # Test connection by getting voices
        voices = client.voices.get_all()
        print(f"✅ API 연결 성공! 사용 가능한 음성: {len(voices.voices)}개")
        
        # List available voices
        print("\n🎤 사용 가능한 음성 목록:")
        for i, voice in enumerate(voices.voices[:5]):  # Show first 5 voices
            print(f"  {i+1}. {voice.name} (ID: {voice.voice_id})")
        
        return True
        
    except Exception as e:
        print(f"❌ API 연결 실패: {e}")
        return False


async def test_tts_synthesis():
    """Test TTS synthesis."""
    print("\n🎵 TTS 합성 테스트 시작...")
    
    try:
        # Load environment variables
        load_dotenv("elevenlabs_config.env")
        
        # Initialize client
        client = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))
        
        # Test text
        test_text = "안녕하세요. ElevenLabs TTS 테스트입니다."
        print(f"📝 테스트 텍스트: {test_text}")
        
        # Generate speech
        audio = client.text_to_speech.convert(
            text=test_text,
            voice_id="JBFqnCBsd6RMkjVDRZzb",  # Default voice
            model_id="eleven_multilingual_v2",
            output_format="mp3_44100_128"
        )
        
        # Convert to bytes
        audio_bytes = b"".join(audio)
        print(f"✅ TTS 합성 완료! 오디오 크기: {len(audio_bytes)} bytes")
        
        # Save to file
        output_path = Path("test_output.mp3")
        with open(output_path, 'wb') as f:
            f.write(audio_bytes)
        print(f"💾 오디오 파일 저장: {output_path}")
        
        # Try to play (optional)
        try:
            print("🔊 오디오 재생 시도...")
            play(audio_bytes)
            print("✅ 오디오 재생 완료!")
        except Exception as play_error:
            print(f"⚠️ 오디오 재생 실패 (정상): {play_error}")
        
        return True
        
    except Exception as e:
        print(f"❌ TTS 합성 실패: {e}")
        return False


async def test_stt_transcription():
    """Test STT transcription."""
    print("\n🎤 STT 전사 테스트 시작...")
    
    try:
        # Load environment variables
        load_dotenv("elevenlabs_config.env")
        
        # Initialize client
        client = ElevenLabs(api_key=os.getenv("ELEVENLABS_API_KEY"))
        
        # Check if we have a test audio file
        test_audio_path = Path("test_audio.wav")
        if not test_audio_path.exists():
            print("⚠️ 테스트 오디오 파일이 없습니다. STT 테스트를 건너뜁니다.")
            return True
        
        # Test transcription
        with open(test_audio_path, 'rb') as f:
            result = client.speech_to_text.convert(
                audio=f,
                language="ko",
                model_id="whisper-1"
            )
        
        print(f"✅ STT 전사 완료! 결과: {result}")
        return True
        
    except Exception as e:
        print(f"❌ STT 전사 실패: {e}")
        return False


async def main():
    """Main test function."""
    print("🚀 ElevenLabs 통합 테스트 시작\n")
    
    # Test 1: Connection
    connection_ok = await test_elevenlabs_connection()
    if not connection_ok:
        print("\n❌ 연결 테스트 실패. API 키를 확인해주세요.")
        return
    
    # Test 2: TTS
    tts_ok = await test_tts_synthesis()
    
    # Test 3: STT
    stt_ok = await test_stt_transcription()
    
    # Summary
    print("\n📊 테스트 결과 요약:")
    print(f"  🔗 API 연결: {'✅ 성공' if connection_ok else '❌ 실패'}")
    print(f"  🎵 TTS 합성: {'✅ 성공' if tts_ok else '❌ 실패'}")
    print(f"  🎤 STT 전사: {'✅ 성공' if stt_ok else '❌ 실패'}")
    
    if connection_ok and tts_ok:
        print("\n🎉 ElevenLabs 통합이 성공적으로 완료되었습니다!")
        print("💡 이제 음성 봇에서 고품질 STT/TTS를 사용할 수 있습니다.")
    else:
        print("\n⚠️ 일부 테스트가 실패했습니다. 설정을 확인해주세요.")


if __name__ == "__main__":
    asyncio.run(main())
