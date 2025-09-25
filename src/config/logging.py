"""Logging configuration for voice communication bot."""

import logging
import logging.handlers
import sys
from pathlib import Path
from typing import Optional

import structlog
from structlog.stdlib import LoggerFactory

from .settings import get_settings


def setup_logging() -> None:
    """Setup structured logging for the application."""
    settings = get_settings()
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer()
        ],
        context_class=dict,
        logger_factory=LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, settings.logging.level.upper()))
    
    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, settings.logging.level.upper()))
    
    if settings.logging.format == "json":
        console_formatter = structlog.stdlib.ProcessorFormatter(
            processor=structlog.dev.ConsoleRenderer(colors=True)
        )
    else:
        console_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
    
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler (if configured)
    if settings.logging.file_path:
        log_file = Path(settings.logging.file_path)
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_file,
            maxBytes=settings.logging.max_file_size,
            backupCount=settings.logging.backup_count,
            encoding="utf-8"
        )
        file_handler.setLevel(getattr(logging, settings.logging.level.upper()))
        
        if settings.logging.format == "json":
            file_formatter = structlog.stdlib.ProcessorFormatter(
                processor=structlog.processors.JSONRenderer()
            )
        else:
            file_formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )
        
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
    
    # Set specific logger levels
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance."""
    return structlog.get_logger(name)


class VoiceBotLogger:
    """Voice bot specific logger with context."""
    
    def __init__(self, name: str):
        self.logger = get_logger(name)
    
    def log_session_start(self, session_id: str, mission_id: str) -> None:
        """Log session start."""
        self.logger.info(
            "Session started",
            session_id=session_id,
            mission_id=mission_id,
            event="session_start"
        )
    
    def log_session_end(self, session_id: str, status: str, duration: float) -> None:
        """Log session end."""
        self.logger.info(
            "Session ended",
            session_id=session_id,
            status=status,
            duration=duration,
            event="session_end"
        )
    
    def log_voice_packet_received(self, session_id: str, packet_id: str, size: int) -> None:
        """Log voice packet received."""
        self.logger.debug(
            "Voice packet received",
            session_id=session_id,
            packet_id=packet_id,
            size=size,
            event="voice_packet_received"
        )
    
    def log_stt_result(self, session_id: str, stt_id: str, text: str, confidence: float, processing_time: float) -> None:
        """Log STT result."""
        self.logger.info(
            "STT result",
            session_id=session_id,
            stt_id=stt_id,
            text=text,
            confidence=confidence,
            processing_time=processing_time,
            event="stt_result"
        )
    
    def log_ai_response(self, session_id: str, response_id: str, text: str, response_type: str, mission_completed: bool, processing_time: float) -> None:
        """Log AI response."""
        self.logger.info(
            "AI response",
            session_id=session_id,
            response_id=response_id,
            text=text,
            response_type=response_type,
            mission_completed=mission_completed,
            processing_time=processing_time,
            event="ai_response"
        )
    
    def log_tts_result(self, session_id: str, text: str, audio_size: int, processing_time: float) -> None:
        """Log TTS result."""
        self.logger.info(
            "TTS result",
            session_id=session_id,
            text=text,
            audio_size=audio_size,
            processing_time=processing_time,
            event="tts_result"
        )
    
    def log_error(self, session_id: str, error: str, error_type: str, **kwargs) -> None:
        """Log error."""
        self.logger.error(
            "Error occurred",
            session_id=session_id,
            error=error,
            error_type=error_type,
            **kwargs,
            event="error"
        )
    
    def log_api_call(self, service: str, endpoint: str, method: str, status_code: int, response_time: float, **kwargs) -> None:
        """Log API call."""
        self.logger.info(
            "API call",
            service=service,
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            response_time=response_time,
            **kwargs,
            event="api_call"
        )
