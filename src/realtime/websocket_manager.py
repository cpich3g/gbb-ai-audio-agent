"""
GPT-4o Realtime WebSocket Manager

Manages WebSocket connections to Azure OpenAI's GPT-4o Realtime API.
Integrates with existing FastAPI app infrastructure and maintains
compatibility with current session management.
"""

import asyncio
import json
import time
from typing import Dict, Optional, Any, Callable
from contextlib import asynccontextmanager

import aiohttp
from fastapi import WebSocket, WebSocketDisconnect
from opentelemetry import trace
from opentelemetry.trace import SpanKind

from utils.azure_auth import get_credential, get_bearer_token_provider
from utils.ml_logging import get_logger
from utils.trace_context import TraceContext

logger = get_logger(__name__)
tracer = trace.get_tracer(__name__)


class GPT4oRealtimeManager:
    """
    Manages GPT-4o Realtime API WebSocket connections.
    
    This class handles the lifecycle of real-time sessions including:
    - WebSocket connection management to Azure OpenAI
    - Session coordination with existing infrastructure
    - Event routing and message handling
    - Error handling and recovery
    """
    
    def __init__(
        self,
        azure_endpoint: str,
        deployment: str,
        api_version: str = "2025-04-01-preview",
        api_key: Optional[str] = None,
    ):
        """
        Initialize the GPT-4o Realtime Manager.
        
        Args:
            azure_endpoint: Azure OpenAI endpoint URL
            deployment: GPT-4o realtime deployment name
            api_version: API version for realtime endpoint
            api_key: Optional API key (uses managed identity if not provided)
        """
        self.azure_endpoint = azure_endpoint.rstrip("/")
        self.deployment = deployment
        self.api_version = api_version
        self.api_key = api_key
        
        # Active sessions tracking
        self.active_sessions: Dict[str, "RealtimeSession"] = {}
        
        # Authentication setup
        if not self.api_key:
            self.credential = get_credential()
            self.token_provider = get_bearer_token_provider(
                self.credential, "https://cognitiveservices.azure.com/.default"
            )
        else:
            self.credential = None
            self.token_provider = None
            
        logger.info(f"GPT-4o Realtime Manager initialized for deployment: {deployment}")
    
    def _build_websocket_url(self) -> str:
        """Build the WebSocket URL for GPT-4o Realtime API."""
        base_url = self.azure_endpoint.replace("https://", "wss://")
        params = f"api-version={self.api_version}&deployment={self.deployment}"
        
        if self.api_key:
            params += f"&api-key={self.api_key}"
            
        return f"{base_url}/openai/realtime?{params}"
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Get authentication headers for WebSocket connection."""
        headers = {
            "User-Agent": "gbb-ai-audio-agent/1.0",
            "Accept": "application/json",
        }
        
        if not self.api_key and self.token_provider:
            token = self.token_provider()
            headers["Authorization"] = f"Bearer {token}"
            
        return headers
    
    async def create_session(
        self, 
        call_connection_id: str,
        session_config: Optional[Dict[str, Any]] = None
    ) -> "RealtimeSession":
        """
        Create a new GPT-4o Realtime session.
        
        Args:
            call_connection_id: Correlation ID from existing call session
            session_config: Optional session configuration override
            
        Returns:
            RealtimeSession instance for managing the session
        """
        session_id = f"realtime_{call_connection_id}_{int(time.time())}"
        
        with tracer.start_as_current_span(
            "gpt4o.realtime.create_session",
            kind=SpanKind.CLIENT,
            attributes={
                "rt.session.id": session_id,
                "rt.call.connection_id": call_connection_id,
                "gpt4o.deployment": self.deployment,
                "service.name": "gpt4o-realtime",
            }
        ) as span:
            try:
                session = RealtimeSession(
                    session_id=session_id,
                    call_connection_id=call_connection_id,
                    manager=self,
                    config=session_config
                )
                
                self.active_sessions[session_id] = session
                span.set_attribute("rt.session.created", True)
                
                logger.info(f"Created realtime session {session_id} for call {call_connection_id}")
                return session
                
            except Exception as e:
                span.record_exception(e)
                span.set_attribute("rt.session.created", False)
                logger.error(f"Failed to create realtime session: {e}")
                raise
    
    async def remove_session(self, session_id: str) -> None:
        """Remove a session from active tracking."""
        if session_id in self.active_sessions:
            session = self.active_sessions.pop(session_id)
            await session.cleanup()
            logger.info(f"Removed realtime session {session_id}")
    
    async def handle_client_websocket(
        self, 
        websocket: WebSocket, 
        call_connection_id: str,
        event_handler: Optional[Callable] = None
    ) -> None:
        """
        Handle incoming WebSocket connection from client.
        
        Args:
            websocket: FastAPI WebSocket connection
            call_connection_id: Call correlation ID
            event_handler: Optional custom event handler
        """
        await websocket.accept()
        session = None
        
        try:
            # Create realtime session
            session = await self.create_session(call_connection_id)
            
            # Connect to GPT-4o Realtime API
            await session.connect()
            
            # Start bidirectional message forwarding
            await asyncio.gather(
                self._forward_client_to_gpt4o(websocket, session),
                self._forward_gpt4o_to_client(session, websocket, event_handler),
                return_exceptions=True
            )
            
        except WebSocketDisconnect:
            logger.info(f"Client disconnected for call {call_connection_id}")
        except Exception as e:
            logger.error(f"WebSocket error for call {call_connection_id}: {e}")
            if websocket.client_state.CONNECTED:
                await websocket.close(code=1011, reason=f"Server error: {str(e)}")
        finally:
            if session:
                await self.remove_session(session.session_id)
    
    async def _forward_client_to_gpt4o(self, websocket: WebSocket, session: "RealtimeSession") -> None:
        """Forward messages from client to GPT-4o Realtime API."""
        try:
            async for message in websocket.iter_text():
                if session.gpt4o_websocket:
                    await session.gpt4o_websocket.send_str(message)
        except Exception as e:
            logger.error(f"Error forwarding client message: {e}")
    
    async def _forward_gpt4o_to_client(
        self, 
        session: "RealtimeSession", 
        websocket: WebSocket,
        event_handler: Optional[Callable] = None
    ) -> None:
        """Forward messages from GPT-4o API to client."""
        try:
            if not session.gpt4o_websocket:
                return
                
            async for msg in session.gpt4o_websocket:
                if msg.type == aiohttp.WSMsgType.TEXT:
                    message_data = json.loads(msg.data)
                    
                    # Optional custom event handling
                    if event_handler:
                        processed_message = await event_handler(message_data, session)
                        if processed_message:
                            message_data = processed_message
                    
                    # Forward to client
                    await websocket.send_text(json.dumps(message_data))
                    
                elif msg.type == aiohttp.WSMsgType.ERROR:
                    logger.error(f"GPT-4o WebSocket error: {session.gpt4o_websocket.exception()}")
                    break
                    
        except Exception as e:
            logger.error(f"Error forwarding GPT-4o message: {e}")


class RealtimeSession:
    """
    Represents an active GPT-4o Realtime session.
    
    Manages the lifecycle of a single real-time conversation including
    WebSocket connection to GPT-4o API, session configuration, and cleanup.
    """
    
    def __init__(
        self,
        session_id: str,
        call_connection_id: str,
        manager: GPT4oRealtimeManager,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize a realtime session.
        
        Args:
            session_id: Unique session identifier
            call_connection_id: Correlation ID from existing call
            manager: Reference to the realtime manager
            config: Optional session configuration
        """
        self.session_id = session_id
        self.call_connection_id = call_connection_id
        self.manager = manager
        self.config = config or self._default_session_config()
        
        # WebSocket connection to GPT-4o API
        self.gpt4o_websocket: Optional[aiohttp.ClientWebSocketResponse] = None
        self.client_session: Optional[aiohttp.ClientSession] = None
        
        # Session state
        self.connected = False
        self.conversation_items = []
        
    def _default_session_config(self) -> Dict[str, Any]:
        """Default session configuration for GPT-4o Realtime API."""
        return {
            "modalities": ["text", "audio"],
            "instructions": (
                "You are a helpful AI assistant integrated with Azure services. "
                "Keep responses concise and natural for voice interaction. "
                "When using tools, provide clear verbal feedback about actions taken."
            ),
            "voice": "alloy",
            "input_audio_format": "pcm16",
            "output_audio_format": "pcm16",
            "input_audio_transcription": {
                "model": "whisper-1"
            },
            "turn_detection": {
                "type": "server_vad",
                "threshold": 0.5,
                "prefix_padding_ms": 300,
                "silence_duration_ms": 300
            },
            "tools": [],  # Will be populated by function registry
            "tool_choice": "auto",
            "temperature": 0.8,
            "max_response_output_tokens": "inf"
        }
    
    async def connect(self) -> None:
        """Establish connection to GPT-4o Realtime API."""
        url = self.manager._build_websocket_url()
        headers = self.manager._get_auth_headers()
        
        try:
            self.client_session = aiohttp.ClientSession()
            self.gpt4o_websocket = await self.client_session.ws_connect(
                url, headers=headers
            )
            self.connected = True
            
            # Send initial session configuration
            await self._send_session_update()
            
            logger.info(f"Connected to GPT-4o Realtime API for session {self.session_id}")
            
        except Exception as e:
            logger.error(f"Failed to connect to GPT-4o API: {e}")
            await self.cleanup()
            raise
    
    async def _send_session_update(self) -> None:
        """Send session configuration to GPT-4o API."""
        if not self.gpt4o_websocket:
            return
            
        session_update = {
            "type": "session.update",
            "session": self.config
        }
        
        await self.gpt4o_websocket.send_str(json.dumps(session_update))
        logger.debug(f"Sent session update for {self.session_id}")
    
    async def cleanup(self) -> None:
        """Clean up session resources."""
        self.connected = False
        
        if self.gpt4o_websocket and not self.gpt4o_websocket.closed:
            await self.gpt4o_websocket.close()
            
        if self.client_session and not self.client_session.closed:
            await self.client_session.close()
            
        logger.debug(f"Cleaned up session {self.session_id}")