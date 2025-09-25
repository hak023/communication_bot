"""Validation utilities for voice communication bot."""

import re
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, ValidationError as PydanticValidationError


class ValidationError(Exception):
    """Custom validation error."""
    
    def __init__(self, message: str, field: Optional[str] = None, code: Optional[str] = None):
        """Initialize validation error."""
        super().__init__(message)
        self.message = message
        self.field = field
        self.code = code


def validate_audio_data(audio_data: bytes, max_size: int = 10 * 1024 * 1024) -> bool:
    """Validate audio data."""
    if not isinstance(audio_data, bytes):
        raise ValidationError("Audio data must be bytes", "audio_data", "INVALID_TYPE")
    
    if len(audio_data) == 0:
        raise ValidationError("Audio data cannot be empty", "audio_data", "EMPTY_DATA")
    
    if len(audio_data) > max_size:
        raise ValidationError(f"Audio data too large (max {max_size} bytes)", "audio_data", "SIZE_EXCEEDED")
    
    return True


def validate_text_input(text: str, max_length: int = 1000, min_length: int = 1) -> bool:
    """Validate text input."""
    if not isinstance(text, str):
        raise ValidationError("Text must be string", "text", "INVALID_TYPE")
    
    if len(text.strip()) < min_length:
        raise ValidationError(f"Text too short (min {min_length} characters)", "text", "TOO_SHORT")
    
    if len(text) > max_length:
        raise ValidationError(f"Text too long (max {max_length} characters)", "text", "TOO_LONG")
    
    return True


def validate_session_id(session_id: str) -> bool:
    """Validate session ID format."""
    if not isinstance(session_id, str):
        raise ValidationError("Session ID must be string", "session_id", "INVALID_TYPE")
    
    # UUID format validation (basic)
    uuid_pattern = r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$'
    if not re.match(uuid_pattern, session_id, re.IGNORECASE):
        raise ValidationError("Invalid session ID format", "session_id", "INVALID_FORMAT")
    
    return True


def validate_mission_id(mission_id: str) -> bool:
    """Validate mission ID format."""
    if not isinstance(mission_id, str):
        raise ValidationError("Mission ID must be string", "mission_id", "INVALID_TYPE")
    
    if len(mission_id.strip()) == 0:
        raise ValidationError("Mission ID cannot be empty", "mission_id", "EMPTY_ID")
    
    # Allow alphanumeric and hyphens
    if not re.match(r'^[a-zA-Z0-9-_]+$', mission_id):
        raise ValidationError("Mission ID contains invalid characters", "mission_id", "INVALID_CHARACTERS")
    
    return True


def validate_confidence_score(confidence: float) -> bool:
    """Validate confidence score."""
    if not isinstance(confidence, (int, float)):
        raise ValidationError("Confidence must be numeric", "confidence", "INVALID_TYPE")
    
    if not 0.0 <= confidence <= 1.0:
        raise ValidationError("Confidence must be between 0.0 and 1.0", "confidence", "OUT_OF_RANGE")
    
    return True


def validate_processing_time(processing_time: float) -> bool:
    """Validate processing time."""
    if not isinstance(processing_time, (int, float)):
        raise ValidationError("Processing time must be numeric", "processing_time", "INVALID_TYPE")
    
    if processing_time < 0:
        raise ValidationError("Processing time cannot be negative", "processing_time", "NEGATIVE_TIME")
    
    if processing_time > 300:  # 5 minutes max
        raise ValidationError("Processing time too long", "processing_time", "TOO_LONG")
    
    return True


def validate_udp_packet(packet_data: bytes, max_size: int = 65507) -> bool:
    """Validate UDP packet data."""
    if not isinstance(packet_data, bytes):
        raise ValidationError("Packet data must be bytes", "packet_data", "INVALID_TYPE")
    
    if len(packet_data) == 0:
        raise ValidationError("Packet data cannot be empty", "packet_data", "EMPTY_DATA")
    
    if len(packet_data) > max_size:
        raise ValidationError(f"Packet too large (max {max_size} bytes)", "packet_data", "SIZE_EXCEEDED")
    
    return True


def validate_api_response(response_data: Dict[str, Any]) -> bool:
    """Validate API response data."""
    if not isinstance(response_data, dict):
        raise ValidationError("Response data must be dictionary", "response_data", "INVALID_TYPE")
    
    required_fields = ["text", "confidence", "processing_time"]
    for field in required_fields:
        if field not in response_data:
            raise ValidationError(f"Missing required field: {field}", field, "MISSING_FIELD")
    
    # Validate text
    if not isinstance(response_data["text"], str):
        raise ValidationError("Text must be string", "text", "INVALID_TYPE")
    
    # Validate confidence
    validate_confidence_score(response_data["confidence"])
    
    # Validate processing time
    validate_processing_time(response_data["processing_time"])
    
    return True


def validate_mission_config(mission_config: Dict[str, Any]) -> bool:
    """Validate mission configuration."""
    if not isinstance(mission_config, dict):
        raise ValidationError("Mission config must be dictionary", "mission_config", "INVALID_TYPE")
    
    required_fields = ["title", "description", "expected_response"]
    for field in required_fields:
        if field not in mission_config:
            raise ValidationError(f"Missing required field: {field}", field, "MISSING_FIELD")
        
        if not isinstance(mission_config[field], str):
            raise ValidationError(f"{field} must be string", field, "INVALID_TYPE")
        
        if len(mission_config[field].strip()) == 0:
            raise ValidationError(f"{field} cannot be empty", field, "EMPTY_FIELD")
    
    # Validate optional fields
    if "max_retries" in mission_config:
        max_retries = mission_config["max_retries"]
        if not isinstance(max_retries, int) or max_retries < 1 or max_retries > 10:
            raise ValidationError("max_retries must be integer between 1 and 10", "max_retries", "INVALID_RANGE")
    
    if "timeout_seconds" in mission_config:
        timeout = mission_config["timeout_seconds"]
        if not isinstance(timeout, (int, float)) or timeout < 60 or timeout > 1800:
            raise ValidationError("timeout_seconds must be between 60 and 1800", "timeout_seconds", "INVALID_RANGE")
    
    return True


def validate_environment_variables(required_vars: List[str]) -> bool:
    """Validate required environment variables."""
    import os
    
    missing_vars = []
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        raise ValidationError(f"Missing required environment variables: {', '.join(missing_vars)}", "env_vars", "MISSING_VARS")
    
    return True


def sanitize_text(text: str) -> str:
    """Sanitize text input."""
    if not isinstance(text, str):
        return ""
    
    # Remove control characters except newlines and tabs
    sanitized = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]', '', text)
    
    # Limit length
    if len(sanitized) > 1000:
        sanitized = sanitized[:1000]
    
    return sanitized.strip()


def validate_korean_text(text: str) -> bool:
    """Validate Korean text input."""
    if not isinstance(text, str):
        raise ValidationError("Text must be string", "text", "INVALID_TYPE")
    
    # Check for Korean characters
    korean_pattern = r'[가-힣]'
    if not re.search(korean_pattern, text):
        raise ValidationError("Text must contain Korean characters", "text", "NO_KOREAN")
    
    return True


def validate_phone_number(phone: str) -> bool:
    """Validate phone number format."""
    if not isinstance(phone, str):
        raise ValidationError("Phone must be string", "phone", "INVALID_TYPE")
    
    # Korean phone number patterns
    patterns = [
        r'^010-\d{4}-\d{4}$',  # 010-1234-5678
        r'^010\d{8}$',         # 01012345678
        r'^\+82-10-\d{4}-\d{4}$',  # +82-10-1234-5678
    ]
    
    for pattern in patterns:
        if re.match(pattern, phone):
            return True
    
    raise ValidationError("Invalid phone number format", "phone", "INVALID_FORMAT")
