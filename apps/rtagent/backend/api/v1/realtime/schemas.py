"""
GPT-4o Realtime API Pydantic Schemas

Data models for GPT-4o Realtime API requests, responses, and events.
Provides type safety and validation for real-time voice interactions.
"""

from datetime import datetime
from typing import Dict, Any, Optional, List, Union
from pydantic import BaseModel, Field
from enum import Enum


# =============================================================================
# Enums
# =============================================================================

class RealtimeVoice(str, Enum):
    """Supported voice options for GPT-4o Realtime API."""
    ALLOY = "alloy"
    ECHO = "echo"
    SHIMMER = "shimmer"
    ASH = "ash"
    BALLAD = "ballad"
    CORAL = "coral"
    SAGE = "sage"
    VERSE = "verse"


class AudioFormat(str, Enum):
    """Supported audio formats for GPT-4o Realtime API."""
    PCM16 = "pcm16"
    G711_ULAW = "g711_ulaw"
    G711_ALAW = "g711_alaw"


class ModalityType(str, Enum):
    """Supported modalities for GPT-4o Realtime API."""
    TEXT = "text"
    AUDIO = "audio"


class ToolChoice(str, Enum):
    """Tool choice options for function calling."""
    AUTO = "auto"
    NONE = "none"
    REQUIRED = "required"


class TurnDetectionType(str, Enum):
    """Turn detection types for voice activity detection."""
    SERVER_VAD = "server_vad"
    SEMANTIC_VAD = "semantic_vad"


# =============================================================================
# Session Configuration
# =============================================================================

class TurnDetectionConfig(BaseModel):
    """Voice Activity Detection configuration."""
    type: TurnDetectionType
    threshold: float = Field(default=0.5, ge=0.0, le=1.0)
    prefix_padding_ms: int = Field(default=300, ge=0)
    silence_duration_ms: int = Field(default=300, ge=0)
    create_response: bool = True
    interrupt_response: bool = True


class TranscriptionConfig(BaseModel):
    """Audio transcription configuration."""
    model: str = "whisper-1"
    language: Optional[str] = None
    prompt: Optional[str] = None


class FunctionToolSchema(BaseModel):
    """Function tool schema for GPT-4o Realtime API."""
    type: str = "function"
    name: str
    description: str
    parameters: Dict[str, Any]


class SessionConfig(BaseModel):
    """Complete session configuration for GPT-4o Realtime API."""
    modalities: List[ModalityType] = [ModalityType.TEXT, ModalityType.AUDIO]
    instructions: str
    voice: RealtimeVoice = RealtimeVoice.ALLOY
    input_audio_format: AudioFormat = AudioFormat.PCM16
    output_audio_format: AudioFormat = AudioFormat.PCM16
    input_audio_transcription: Optional[TranscriptionConfig] = None
    turn_detection: Optional[TurnDetectionConfig] = None
    tools: List[FunctionToolSchema] = []
    tool_choice: str = ToolChoice.AUTO
    temperature: float = Field(default=0.8, ge=0.6, le=1.2)
    max_response_output_tokens: Union[int, str] = "inf"


# =============================================================================
# WebSocket Messages
# =============================================================================

class SessionUpdateMessage(BaseModel):
    """Session update message to configure GPT-4o session."""
    type: str = "session.update"
    session: SessionConfig


class InputAudioBufferAppendMessage(BaseModel):
    """Message to append audio to input buffer."""
    type: str = "input_audio_buffer.append"
    audio: str  # Base64 encoded audio


class InputAudioBufferCommitMessage(BaseModel):
    """Message to commit input audio buffer."""
    type: str = "input_audio_buffer.commit"


class InputAudioBufferClearMessage(BaseModel):
    """Message to clear input audio buffer."""
    type: str = "input_audio_buffer.clear"


class ResponseCreateMessage(BaseModel):
    """Message to trigger response generation."""
    type: str = "response.create"
    response: Optional[Dict[str, Any]] = None


class ResponseCancelMessage(BaseModel):
    """Message to cancel ongoing response."""
    type: str = "response.cancel"


class ConversationItemCreateMessage(BaseModel):
    """Message to add item to conversation."""
    type: str = "conversation.item.create"
    previous_item_id: Optional[str] = None
    item: Dict[str, Any]


# =============================================================================
# WebSocket Connection
# =============================================================================

class RealtimeConnectionRequest(BaseModel):
    """Request to establish realtime connection."""
    call_connection_id: str = Field(..., description="ACS call connection ID for correlation")
    deployment: Optional[str] = Field(default="gpt-4o-realtime-preview", description="GPT-4o deployment name")
    voice: Optional[RealtimeVoice] = Field(default=RealtimeVoice.ALLOY, description="Voice selection")
    enable_vad: Optional[bool] = Field(default=True, description="Enable voice activity detection")
    enable_transcription: Optional[bool] = Field(default=True, description="Enable input audio transcription")
    custom_instructions: Optional[str] = Field(default=None, description="Custom system instructions")


class RealtimeConnectionInfo(BaseModel):
    """Information about an established realtime connection."""
    session_id: str
    call_connection_id: str
    deployment: str
    voice: RealtimeVoice
    created_at: datetime
    status: str
    configuration: SessionConfig


# =============================================================================
# Session Management
# =============================================================================

class RealtimeSessionStatus(BaseModel):
    """Status information for a realtime session."""
    session_id: str
    call_connection_id: str
    status: str
    created_at: datetime
    last_activity: datetime
    conversation_items: int
    function_calls_made: int
    deployment: str
    voice: RealtimeVoice


class RealtimeSessionListResponse(BaseModel):
    """Response containing list of active realtime sessions."""
    sessions: List[RealtimeSessionStatus]
    total_count: int
    active_count: int


# =============================================================================
# Health and Status
# =============================================================================

class RealtimeHealthResponse(BaseModel):
    """Health check response for realtime services."""
    status: str
    realtime_enabled: bool
    endpoint_configured: bool
    active_sessions: int
    max_sessions: int
    deployment: str
    last_check: datetime


class RealtimeCapabilitiesResponse(BaseModel):
    """Capabilities and configuration information."""
    enabled: bool
    endpoint: str
    deployment: str
    supported_voices: List[RealtimeVoice]
    supported_formats: List[AudioFormat]
    max_concurrent_sessions: int
    features: Dict[str, bool]


# =============================================================================
# Error Responses
# =============================================================================

class RealtimeErrorResponse(BaseModel):
    """Error response for realtime API operations."""
    error: str
    error_code: str
    details: Optional[Dict[str, Any]] = None
    session_id: Optional[str] = None
    timestamp: datetime


# =============================================================================
# Events and Analytics
# =============================================================================

class RealtimeEventInfo(BaseModel):
    """Information about a realtime event."""
    event_type: str
    session_id: str
    timestamp: datetime
    data: Dict[str, Any]


class RealtimeSessionMetrics(BaseModel):
    """Metrics for a realtime session."""
    session_id: str
    duration_seconds: int
    audio_input_duration_ms: int
    audio_output_duration_ms: int
    conversation_turns: int
    function_calls: int
    average_response_time_ms: float
    total_tokens_used: Optional[int] = None