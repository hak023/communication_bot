"""Mission management service."""

import json
from pathlib import Path
from typing import List, Optional

from ..config import get_settings
from ..config.logging import VoiceBotLogger
from ..models import Mission
from ..utils.validation import validate_mission_config


class MissionService:
    """Mission management service."""
    
    def __init__(self):
        """Initialize mission service."""
        self.settings = get_settings()
        self.logger = VoiceBotLogger("MissionService")
        self._missions = {}
        self._current_mission = None
    
    async def load_mission(self, mission_file: str) -> Mission:
        """Load mission from file."""
        try:
            mission_path = Path(mission_file)
            if not mission_path.exists():
                raise FileNotFoundError(f"Mission file not found: {mission_file}")
            
            with open(mission_path, 'r', encoding='utf-8') as f:
                mission_data = json.load(f)
            
            # Validate mission data
            validate_mission_config(mission_data)
            
            # Create mission object
            mission = Mission(
                mission_id=mission_data.get("mission_id", ""),
                title=mission_data["title"],
                description=mission_data["description"],
                expected_response=mission_data["expected_response"],
                success_message=mission_data.get("success_message", "그렇게 준비해 드리겠습니다."),
                failure_message=mission_data.get("failure_message", "주문을 취소해 드리겠습니다."),
                max_retries=mission_data.get("max_retries", 3),
                timeout_seconds=mission_data.get("timeout_seconds", 300),
                keywords=mission_data.get("keywords", []),
                negative_keywords=mission_data.get("negative_keywords", []),
                is_active=mission_data.get("is_active", True)
            )
            
            # Validate mission object
            errors = mission.validate_mission()
            if errors:
                raise ValueError(f"Mission validation failed: {', '.join(errors)}")
            
            # Store mission
            self._missions[mission.mission_id] = mission
            self._current_mission = mission
            
            self.logger.logger.info(
                "Mission loaded",
                mission_id=mission.mission_id,
                title=mission.title,
                event="mission_loaded"
            )
            
            return mission
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="MISSION_LOAD_ERROR"
            )
            raise RuntimeError(f"Failed to load mission: {e}")
    
    async def load_mission_from_config(self) -> Mission:
        """Load mission from default config file."""
        mission_file = self.settings.mission_file
        return await self.load_mission(mission_file)
    
    async def validate_mission(self, mission: Mission) -> bool:
        """Validate mission configuration."""
        try:
            errors = mission.validate_mission()
            if errors:
                self.logger.log_error(
                    session_id="",
                    error=f"Mission validation errors: {', '.join(errors)}",
                    error_type="MISSION_VALIDATION_ERROR"
                )
                return False
            
            return True
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="MISSION_VALIDATION_ERROR"
            )
            return False
    
    async def get_current_mission(self) -> Optional[Mission]:
        """Get current active mission."""
        return self._current_mission
    
    async def set_current_mission(self, mission_id: str) -> bool:
        """Set current mission by ID."""
        try:
            if mission_id in self._missions:
                self._current_mission = self._missions[mission_id]
                return True
            else:
                self.logger.log_error(
                    session_id="",
                    error=f"Mission not found: {mission_id}",
                    error_type="MISSION_NOT_FOUND"
                )
                return False
                
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="MISSION_SET_ERROR"
            )
            return False
    
    async def get_mission_by_id(self, mission_id: str) -> Optional[Mission]:
        """Get mission by ID."""
        return self._missions.get(mission_id)
    
    async def list_missions(self) -> List[Mission]:
        """List all loaded missions."""
        return list(self._missions.values())
    
    async def create_mission(self, mission_data: dict) -> Mission:
        """Create new mission from data."""
        try:
            # Validate mission data
            validate_mission_config(mission_data)
            
            # Create mission object
            mission = Mission(
                mission_id=mission_data.get("mission_id", ""),
                title=mission_data["title"],
                description=mission_data["description"],
                expected_response=mission_data["expected_response"],
                success_message=mission_data.get("success_message", "그렇게 준비해 드리겠습니다."),
                failure_message=mission_data.get("failure_message", "주문을 취소해 드리겠습니다."),
                max_retries=mission_data.get("max_retries", 3),
                timeout_seconds=mission_data.get("timeout_seconds", 300),
                keywords=mission_data.get("keywords", []),
                negative_keywords=mission_data.get("negative_keywords", []),
                is_active=mission_data.get("is_active", True)
            )
            
            # Validate mission
            if not await self.validate_mission(mission):
                raise ValueError("Mission validation failed")
            
            # Store mission
            self._missions[mission.mission_id] = mission
            
            self.logger.logger.info(
                "Mission created",
                mission_id=mission.mission_id,
                title=mission.title,
                event="mission_created"
            )
            
            return mission
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="MISSION_CREATE_ERROR"
            )
            raise RuntimeError(f"Failed to create mission: {e}")
    
    async def update_mission(self, mission_id: str, updates: dict) -> bool:
        """Update existing mission."""
        try:
            if mission_id not in self._missions:
                self.logger.log_error(
                    session_id="",
                    error=f"Mission not found: {mission_id}",
                    error_type="MISSION_NOT_FOUND"
                )
                return False
            
            mission = self._missions[mission_id]
            
            # Update fields
            for field, value in updates.items():
                if hasattr(mission, field):
                    setattr(mission, field, value)
            
            # Validate updated mission
            if not await self.validate_mission(mission):
                self.logger.log_error(
                    session_id="",
                    error="Mission validation failed after update",
                    error_type="MISSION_UPDATE_VALIDATION_ERROR"
                )
                return False
            
            self.logger.logger.info(
                "Mission updated",
                mission_id=mission_id,
                event="mission_updated"
            )
            
            return True
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="MISSION_UPDATE_ERROR"
            )
            return False
    
    async def delete_mission(self, mission_id: str) -> bool:
        """Delete mission."""
        try:
            if mission_id not in self._missions:
                self.logger.log_error(
                    session_id="",
                    error=f"Mission not found: {mission_id}",
                    error_type="MISSION_NOT_FOUND"
                )
                return False
            
            # Remove mission
            del self._missions[mission_id]
            
            # Clear current mission if it was deleted
            if self._current_mission and self._current_mission.mission_id == mission_id:
                self._current_mission = None
            
            self.logger.logger.info(
                "Mission deleted",
                mission_id=mission_id,
                event="mission_deleted"
            )
            
            return True
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="MISSION_DELETE_ERROR"
            )
            return False
    
    async def save_mission_to_file(self, mission: Mission, file_path: str) -> bool:
        """Save mission to file."""
        try:
            mission_data = {
                "mission_id": mission.mission_id,
                "title": mission.title,
                "description": mission.description,
                "expected_response": mission.expected_response,
                "success_message": mission.success_message,
                "failure_message": mission.failure_message,
                "max_retries": mission.max_retries,
                "timeout_seconds": mission.timeout_seconds,
                "keywords": mission.keywords,
                "negative_keywords": mission.negative_keywords,
                "is_active": mission.is_active
            }
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(mission_data, f, ensure_ascii=False, indent=2)
            
            self.logger.logger.info(
                "Mission saved to file",
                mission_id=mission.mission_id,
                file_path=file_path,
                event="mission_saved"
            )
            
            return True
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="MISSION_SAVE_ERROR"
            )
            return False
    
    async def get_mission_statistics(self) -> dict:
        """Get mission statistics."""
        try:
            total_missions = len(self._missions)
            active_missions = sum(1 for mission in self._missions.values() if mission.is_active)
            
            return {
                "total_missions": total_missions,
                "active_missions": active_missions,
                "inactive_missions": total_missions - active_missions,
                "current_mission_id": self._current_mission.mission_id if self._current_mission else None
            }
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="MISSION_STATS_ERROR"
            )
            return {}
