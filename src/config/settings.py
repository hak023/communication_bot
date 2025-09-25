"""Application settings and configuration."""

import os
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings


class UDPSettings(BaseSettings):
    """UDP communication settings."""
    
    host: str = Field(default="0.0.0.0", env="UDP_HOST")
    port: int = Field(default=8080, env="UDP_PORT")
    buffer_size: int = Field(default=4096, env="UDP_BUFFER_SIZE")
    timeout: float = Field(default=30.0, env="UDP_TIMEOUT")
    
    class Config:
        """Pydantic configuration."""
        env_prefix = "UDP_"


class GoogleCloudSettings(BaseSettings):
    """Google Cloud API settings."""
    
    project_id: str = Field(env="GOOGLE_CLOUD_PROJECT_ID")
    credentials_path: Optional[str] = Field(default=None, env="GOOGLE_CLOUD_CREDENTIALS_PATH")
    stt_language: str = Field(default="ko-KR", env="GOOGLE_CLOUD_STT_LANGUAGE")
    tts_language: str = Field(default="ko-KR", env="GOOGLE_CLOUD_TTS_LANGUAGE")
    tts_voice: str = Field(default="ko-KR-Wavenet-A", env="GOOGLE_CLOUD_TTS_VOICE")
    
    class Config:
        """Pydantic configuration."""
        env_prefix = "GOOGLE_CLOUD_"


class OpenAISettings(BaseSettings):
    """OpenAI API settings."""
    
    api_key: str = Field(env="OPENAI_API_KEY")
    model: str = Field(default="gpt-4", env="OPENAI_MODEL")
    max_tokens: int = Field(default=1000, env="OPENAI_MAX_TOKENS")
    temperature: float = Field(default=0.7, env="OPENAI_TEMPERATURE")
    timeout: float = Field(default=30.0, env="OPENAI_TIMEOUT")
    
    class Config:
        """Pydantic configuration."""
        env_prefix = "OPENAI_"


class AudioSettings(BaseSettings):
    """Audio processing settings."""
    
    sample_rate: int = Field(default=16000, env="AUDIO_SAMPLE_RATE")
    channels: int = Field(default=1, env="AUDIO_CHANNELS")
    silence_threshold: float = Field(default=1.0, env="AUDIO_SILENCE_THRESHOLD")
    max_audio_duration: float = Field(default=60.0, env="AUDIO_MAX_DURATION")
    amr_bitrate: int = Field(default=12200, env="AUDIO_AMR_BITRATE")
    
    class Config:
        """Pydantic configuration."""
        env_prefix = "AUDIO_"


class LoggingSettings(BaseSettings):
    """Logging settings."""
    
    level: str = Field(default="INFO", env="LOG_LEVEL")
    format: str = Field(default="json", env="LOG_FORMAT")
    file_path: Optional[str] = Field(default=None, env="LOG_FILE_PATH")
    max_file_size: int = Field(default=10485760, env="LOG_MAX_FILE_SIZE")  # 10MB
    backup_count: int = Field(default=5, env="LOG_BACKUP_COUNT")
    
    class Config:
        """Pydantic configuration."""
        env_prefix = "LOG_"


class Settings(BaseSettings):
    """Main application settings."""
    
    # Environment
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=False, env="DEBUG")
    
    # API Keys and External Services
    google_cloud: GoogleCloudSettings = Field(default_factory=GoogleCloudSettings)
    openai: OpenAISettings = Field(default_factory=OpenAISettings)
    
    # Communication
    udp: UDPSettings = Field(default_factory=UDPSettings)
    
    # Audio Processing
    audio: AudioSettings = Field(default_factory=AudioSettings)
    
    # Logging
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    
    # Mission Configuration
    mission_file: str = Field(default="config/mission.json", env="MISSION_FILE")
    config_file: str = Field(default="config/config.yaml", env="CONFIG_FILE")
    
    # Performance
    max_concurrent_sessions: int = Field(default=10, env="MAX_CONCURRENT_SESSIONS")
    session_timeout: float = Field(default=300.0, env="SESSION_TIMEOUT")  # 5 minutes
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
_settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get application settings (singleton pattern)."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings


def reload_settings() -> Settings:
    """Reload settings from environment."""
    global _settings
    _settings = Settings()
    return _settings
