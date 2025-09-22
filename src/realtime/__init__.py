"""
GPT-4o Realtime API Integration Module

This module provides WebSocket-based real-time voice interaction capabilities
using Azure OpenAI's GPT-4o Realtime API. It integrates seamlessly with the
existing gbb-ai-audio-agent infrastructure without breaking current functionality.

Key Components:
- WebSocketManager: Manages GPT-4o Realtime API connections
- SessionManager: Coordinates with existing session management
- EventHandlers: Processes real-time events and messages
- AudioProcessor: Handles audio streaming and processing
- FunctionRegistry: Manages function calling with existing tools
"""

from .websocket_manager import GPT4oRealtimeManager
from .session_manager import RealtimeSessionManager
from .event_handlers import RealtimeEventHandler
from .audio_processor import RealtimeAudioProcessor
from .function_registry import RealtimeFunctionRegistry

__all__ = [
    "GPT4oRealtimeManager",
    "RealtimeSessionManager", 
    "RealtimeEventHandler",
    "RealtimeAudioProcessor",
    "RealtimeFunctionRegistry",
]