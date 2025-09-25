"""UDP server for voice packet communication."""

import asyncio
import socket
from typing import Callable, Optional

from ..config import get_settings
from ..config.logging import VoiceBotLogger
from ..models import VoicePacket
from ..utils.validation import validate_udp_packet


class UDPServer:
    """UDP server for receiving voice packets."""
    
    def __init__(self, packet_handler: Optional[Callable[[VoicePacket], None]] = None):
        """Initialize UDP server."""
        self.settings = get_settings()
        self.logger = VoiceBotLogger("UDPServer")
        self.packet_handler = packet_handler
        self._server = None
        self._running = False
        self._transport = None
        self._protocol = None
    
    async def start(self) -> None:
        """Start UDP server."""
        try:
            self.logger.logger.info(
                "Starting UDP server",
                host=self.settings.udp.host,
                port=self.settings.udp.port,
                event="udp_server_start"
            )
            
            # Create UDP endpoint
            loop = asyncio.get_event_loop()
            self._transport, self._protocol = await loop.create_datagram_endpoint(
                lambda: UDPProtocol(self.packet_handler, self.logger),
                local_addr=(self.settings.udp.host, self.settings.udp.port)
            )
            
            self._running = True
            
            self.logger.logger.info(
                "UDP server started successfully",
                host=self.settings.udp.host,
                port=self.settings.udp.port,
                event="udp_server_started"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="UDP_SERVER_START_ERROR"
            )
            raise RuntimeError(f"Failed to start UDP server: {e}")
    
    async def stop(self) -> None:
        """Stop UDP server."""
        try:
            if self._transport:
                self._transport.close()
                self._running = False
                
                self.logger.logger.info(
                    "UDP server stopped",
                    event="udp_server_stopped"
                )
                
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="UDP_SERVER_STOP_ERROR"
            )
    
    def is_running(self) -> bool:
        """Check if server is running."""
        return self._running
    
    def set_packet_handler(self, handler: Callable[[VoicePacket], None]) -> None:
        """Set packet handler function."""
        self.packet_handler = handler
        if self._protocol:
            self._protocol.set_packet_handler(handler)


class UDPProtocol(asyncio.DatagramProtocol):
    """UDP protocol handler."""
    
    def __init__(self, packet_handler: Optional[Callable[[VoicePacket], None]], logger: VoiceBotLogger):
        """Initialize UDP protocol."""
        self.packet_handler = packet_handler
        self.logger = logger
        self.transport = None
        self.sequence_numbers = {}  # Track sequence numbers per session
    
    def connection_made(self, transport):
        """Called when connection is made."""
        self.transport = transport
        self.logger.logger.info(
            "UDP connection made",
            event="udp_connection_made"
        )
    
    def datagram_received(self, data, addr):
        """Called when datagram is received."""
        try:
            # Validate packet data
            validate_udp_packet(data)
            
            # Create voice packet
            packet = VoicePacket(
                session_id="",  # Will be extracted from data or generated
                sequence_number=0,  # Will be extracted from data
                audio_data=data,
                timestamp=asyncio.get_event_loop().time()
            )
            
            # Log packet received
            self.logger.log_voice_packet_received(
                session_id=packet.session_id,
                packet_id=packet.packet_id,
                size=len(data)
            )
            
            # Handle packet if handler is set
            if self.packet_handler:
                try:
                    self.packet_handler(packet)
                except Exception as e:
                    self.logger.log_error(
                        session_id=packet.session_id,
                        error=str(e),
                        error_type="PACKET_HANDLER_ERROR"
                    )
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="UDP_PACKET_ERROR"
            )
    
    def error_received(self, exc):
        """Called when error occurs."""
        self.logger.log_error(
            session_id="",
            error=str(exc),
            error_type="UDP_ERROR"
        )
    
    def connection_lost(self, exc):
        """Called when connection is lost."""
        if exc:
            self.logger.log_error(
                session_id="",
                error=str(exc),
                error_type="UDP_CONNECTION_LOST"
            )
        else:
            self.logger.logger.info(
                "UDP connection lost",
                event="udp_connection_lost"
            )
    
    def set_packet_handler(self, handler: Callable[[VoicePacket], None]) -> None:
        """Set packet handler function."""
        self.packet_handler = handler


class UDPClient:
    """UDP client for sending voice packets."""
    
    def __init__(self):
        """Initialize UDP client."""
        self.settings = get_settings()
        self.logger = VoiceBotLogger("UDPClient")
        self._transport = None
        self._protocol = None
    
    async def connect(self, host: str, port: int) -> None:
        """Connect to UDP server."""
        try:
            loop = asyncio.get_event_loop()
            self._transport, self._protocol = await loop.create_datagram_endpoint(
                lambda: UDPClientProtocol(self.logger),
                remote_addr=(host, port)
            )
            
            self.logger.logger.info(
                "UDP client connected",
                host=host,
                port=port,
                event="udp_client_connected"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="UDP_CLIENT_CONNECT_ERROR"
            )
            raise RuntimeError(f"Failed to connect UDP client: {e}")
    
    async def send_packet(self, packet: VoicePacket) -> None:
        """Send voice packet."""
        try:
            if not self._transport:
                raise RuntimeError("UDP client not connected")
            
            # Validate packet
            validate_udp_packet(packet.audio_data)
            
            # Send packet
            self._transport.sendto(packet.audio_data)
            
            self.logger.logger.debug(
                "Voice packet sent",
                packet_id=packet.packet_id,
                size=len(packet.audio_data),
                event="voice_packet_sent"
            )
            
        except Exception as e:
            self.logger.log_error(
                session_id=packet.session_id,
                error=str(e),
                error_type="UDP_SEND_ERROR"
            )
            raise RuntimeError(f"Failed to send packet: {e}")
    
    async def disconnect(self) -> None:
        """Disconnect UDP client."""
        try:
            if self._transport:
                self._transport.close()
                
                self.logger.logger.info(
                    "UDP client disconnected",
                    event="udp_client_disconnected"
                )
                
        except Exception as e:
            self.logger.log_error(
                session_id="",
                error=str(e),
                error_type="UDP_CLIENT_DISCONNECT_ERROR"
            )


class UDPClientProtocol(asyncio.DatagramProtocol):
    """UDP client protocol handler."""
    
    def __init__(self, logger: VoiceBotLogger):
        """Initialize UDP client protocol."""
        self.logger = logger
        self.transport = None
    
    def connection_made(self, transport):
        """Called when connection is made."""
        self.transport = transport
        self.logger.logger.info(
            "UDP client connection made",
            event="udp_client_connection_made"
        )
    
    def datagram_received(self, data, addr):
        """Called when datagram is received."""
        self.logger.logger.debug(
            "UDP response received",
            size=len(data),
            addr=addr,
            event="udp_response_received"
        )
    
    def error_received(self, exc):
        """Called when error occurs."""
        self.logger.log_error(
            session_id="",
            error=str(exc),
            error_type="UDP_CLIENT_ERROR"
        )
    
    def connection_lost(self, exc):
        """Called when connection is lost."""
        if exc:
            self.logger.log_error(
                session_id="",
                error=str(exc),
                error_type="UDP_CLIENT_CONNECTION_LOST"
            )
        else:
            self.logger.logger.info(
                "UDP client connection lost",
                event="udp_client_connection_lost"
            )
