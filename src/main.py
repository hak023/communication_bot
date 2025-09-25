"""Main application entry point for voice communication bot."""

import asyncio
import signal
import sys
from pathlib import Path

from config import get_settings, setup_logging
from config.logging import VoiceBotLogger
from core import UDPServer, VoiceHandler, ConversationManager
from services import MissionService


class VoiceCommunicationBot:
    """Main voice communication bot application."""
    
    def __init__(self):
        """Initialize voice communication bot."""
        self.settings = get_settings()
        self.logger = VoiceBotLogger("VoiceCommunicationBot")
        
        # Core components
        self.udp_server = None
        self.voice_handler = None
        self.conversation_manager = None
        self.mission_service = None
        
        # Application state
        self.running = False
        self.shutdown_event = asyncio.Event()
    
    async def initialize(self) -> None:
        """Initialize application components."""
        try:
            self.logger.logger.info(
                "Initializing voice communication bot",
                event="app_initialization_start"
            )
            
            # Initialize services
            self.mission_service = MissionService()
            await self.mission_service.load_mission_from_config()
            
            # Initialize core components
            self.voice_handler = VoiceHandler()
            self.conversation_manager = ConversationManager()
            
            # Initialize UDP server
            self.udp_server = UDPServer(packet_handler=self.voice_handler.process_voice_packet)
            
            self.logger.logger.info(
                "Voice communication bot initialized successfully",
                event="app_initialization_complete"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="APP_INITIALIZATION_ERROR"
            )
            raise RuntimeError(f"Failed to initialize application: {e}")
    
    async def start(self) -> None:
        """Start the application."""
        try:
            self.logger.logger.info(
                "Starting voice communication bot",
                event="app_start"
            )
            
            # Start UDP server
            await self.udp_server.start()
            
            # Set up signal handlers
            self._setup_signal_handlers()
            
            # Start background tasks
            asyncio.create_task(self._background_tasks())
            
            self.running = True
            
            self.logger.logger.info(
                "Voice communication bot started successfully",
                host=self.settings.udp.host,
                port=self.settings.udp.port,
                event="app_started"
            )
            
            # Wait for shutdown signal
            await self.shutdown_event.wait()
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="APP_START_ERROR"
            )
            raise RuntimeError(f"Failed to start application: {e}")
    
    async def stop(self) -> None:
        """Stop the application."""
        try:
            self.logger.logger.info(
                "Stopping voice communication bot",
                event="app_stop"
            )
            
            self.running = False
            
            # Stop UDP server
            if self.udp_server:
                await self.udp_server.stop()
            
            # Clean up active sessions
            if self.conversation_manager:
                active_sessions = await self.conversation_manager.get_active_conversations()
                for session in active_sessions:
                    await self.conversation_manager.force_end_conversation(
                        session.session_id, 
                        "APP_SHUTDOWN"
                    )
            
            self.logger.logger.info(
                "Voice communication bot stopped successfully",
                event="app_stopped"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="APP_STOP_ERROR"
            )
    
    def _setup_signal_handlers(self) -> None:
        """Set up signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            self.logger.logger.info(
                f"Received signal {signum}",
                event="signal_received"
            )
            asyncio.create_task(self.shutdown_event.set())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def _background_tasks(self) -> None:
        """Run background maintenance tasks."""
        while self.running:
            try:
                # Check for timed out conversations
                if self.conversation_manager:
                    timed_out = await self.conversation_manager.check_timeouts()
                    if timed_out:
                        self.logger.logger.info(
                            f"Cleaned up {len(timed_out)} timed out conversations",
                            event="timeout_cleanup"
                        )
                
                # Clean up expired sessions
                if self.voice_handler:
                    await self.voice_handler.cleanup_expired_sessions()
                
                # Wait before next check
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                self.logger.log_error(
                    session_id="",
                    error=str(e),
                    error_type="BACKGROUND_TASK_ERROR"
                )
                await asyncio.sleep(5)  # Wait before retrying
    
    async def get_status(self) -> dict:
        """Get application status."""
        try:
            status = {
                "running": self.running,
                "udp_server_running": self.udp_server.is_running() if self.udp_server else False,
                "active_sessions": 0,
                "conversation_stats": {}
            }
            
            if self.conversation_manager:
                status["active_sessions"] = len(await self.conversation_manager.get_active_conversations())
                status["conversation_stats"] = await self.conversation_manager.get_conversation_statistics()
            
            return status
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="STATUS_CHECK_ERROR"
            )
            return {"error": str(e)}


async def main():
    """Main application entry point."""
    try:
        # Setup logging
        setup_logging()
        
        # Create and initialize bot
        bot = VoiceCommunicationBot()
        await bot.initialize()
        
        # Start bot
        await bot.start()
        
    except KeyboardInterrupt:
        print("\\nReceived interrupt signal")
    except Exception as e:
        print(f"Application error: {e}")
        sys.exit(1)
    finally:
        if 'bot' in locals():
            await bot.stop()


if __name__ == "__main__":
    # Run the application
    asyncio.run(main())
