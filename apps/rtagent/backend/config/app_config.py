"""
Application Configuration Objects
=================================

Structured configuration objects using dataclasses for the real-time voice agent.
Provides type-safe access to configuration with validation and easy serialization.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from .connection_config import (
    POOL_SIZE_TTS,
    POOL_SIZE_STT,
    POOL_LOW_WATER_MARK,
    POOL_HIGH_WATER_MARK,
    POOL_ACQUIRE_TIMEOUT,
    MAX_WEBSOCKET_CONNECTIONS,
    CONNECTION_QUEUE_SIZE,
    ENABLE_CONNECTION_LIMITS,
    CONNECTION_WARNING_THRESHOLD,
    CONNECTION_CRITICAL_THRESHOLD,
    CONNECTION_TIMEOUT_SECONDS,
    SESSION_TTL_SECONDS,
    SESSION_CLEANUP_INTERVAL,
    MAX_CONCURRENT_SESSIONS,
    ENABLE_SESSION_PERSISTENCE,
    SESSION_STATE_TTL,
)
from .voice_config import (
    GREETING_VOICE_TTS,
    DEFAULT_VOICE_STYLE,
    DEFAULT_VOICE_RATE,
    TTS_SAMPLE_RATE_UI,
    TTS_SAMPLE_RATE_ACS,
    TTS_CHUNK_SIZE,
    TTS_PROCESSING_TIMEOUT,
    STT_PROCESSING_TIMEOUT,
)
from .feature_flags import (
    ENABLE_PERFORMANCE_LOGGING,
    ENABLE_TRACING,
    METRICS_COLLECTION_INTERVAL,
    POOL_METRICS_INTERVAL,
    DTMF_VALIDATION_ENABLED,
    ENABLE_AUTH_VALIDATION,
)
from .security_config import (
    ALLOWED_ORIGINS,
    ENTRA_EXEMPT_PATHS,
)
from .ai_config import (
    DEFAULT_TEMPERATURE,
    DEFAULT_MAX_TOKENS,
    AOAI_REQUEST_TIMEOUT,
)
from .realtime_config import (
    AZURE_OPENAI_REALTIME_ENDPOINT,
    AZURE_OPENAI_REALTIME_DEPLOYMENT,
    AZURE_OPENAI_REALTIME_API_VERSION,
    REALTIME_VOICE_CHOICE,
    REALTIME_TEMPERATURE,
    REALTIME_MAX_TOKENS,
    REALTIME_ENABLE_VAD,
    REALTIME_VAD_THRESHOLD,
    REALTIME_VAD_PREFIX_PADDING_MS,
    REALTIME_VAD_SILENCE_DURATION_MS,
    REALTIME_ENABLE_TRANSCRIPTION,
    REALTIME_TRANSCRIPTION_MODEL,
    REALTIME_TOOL_CHOICE,
    REALTIME_ENABLE_FUNCTION_CALLING,
    REALTIME_SESSION_TIMEOUT_MINUTES,
    REALTIME_MAX_CONCURRENT_SESSIONS,
    REALTIME_FEATURE_ENABLED,
    REALTIME_ENABLE_HYBRID_PROCESSING,
    REALTIME_FALLBACK_TO_EXISTING_SERVICES,
    REALTIME_DEFAULT_INSTRUCTIONS,
    REALTIME_SAMPLE_RATE,
    REALTIME_INPUT_AUDIO_FORMAT,
    REALTIME_OUTPUT_AUDIO_FORMAT,
)


@dataclass
class SpeechPoolConfig:
    """Configuration for speech service pools."""

    tts_pool_size: int = POOL_SIZE_TTS
    stt_pool_size: int = POOL_SIZE_STT
    low_water_mark: int = POOL_LOW_WATER_MARK
    high_water_mark: int = POOL_HIGH_WATER_MARK
    acquire_timeout: float = POOL_ACQUIRE_TIMEOUT
    stt_timeout: float = STT_PROCESSING_TIMEOUT
    tts_timeout: float = TTS_PROCESSING_TIMEOUT

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tts_pool_size": self.tts_pool_size,
            "stt_pool_size": self.stt_pool_size,
            "low_water_mark": self.low_water_mark,
            "high_water_mark": self.high_water_mark,
            "acquire_timeout": self.acquire_timeout,
            "stt_timeout": self.stt_timeout,
            "tts_timeout": self.tts_timeout,
        }


@dataclass
class ConnectionConfig:
    """Configuration for WebSocket connection management."""

    max_connections: int = MAX_WEBSOCKET_CONNECTIONS
    queue_size: int = CONNECTION_QUEUE_SIZE
    enable_limits: bool = ENABLE_CONNECTION_LIMITS
    warning_threshold: int = CONNECTION_WARNING_THRESHOLD
    critical_threshold: int = CONNECTION_CRITICAL_THRESHOLD
    timeout_seconds: float = CONNECTION_TIMEOUT_SECONDS

    def to_dict(self) -> Dict[str, Any]:
        return {
            "max_connections": self.max_connections,
            "queue_size": self.queue_size,
            "enable_limits": self.enable_limits,
            "warning_threshold": self.warning_threshold,
            "critical_threshold": self.critical_threshold,
            "timeout_seconds": self.timeout_seconds,
        }


@dataclass
class SessionConfig:
    """Configuration for session management."""

    ttl_seconds: int = SESSION_TTL_SECONDS
    cleanup_interval: int = SESSION_CLEANUP_INTERVAL
    max_concurrent_sessions: int = MAX_CONCURRENT_SESSIONS
    enable_persistence: bool = ENABLE_SESSION_PERSISTENCE
    state_ttl: int = SESSION_STATE_TTL

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ttl_seconds": self.ttl_seconds,
            "cleanup_interval": self.cleanup_interval,
            "max_concurrent_sessions": self.max_concurrent_sessions,
            "enable_persistence": self.enable_persistence,
            "state_ttl": self.state_ttl,
        }


@dataclass
class VoiceConfig:
    """Configuration for voice and TTS settings."""

    default_voice: str = GREETING_VOICE_TTS
    default_style: str = DEFAULT_VOICE_STYLE
    default_rate: str = DEFAULT_VOICE_RATE
    sample_rate_ui: int = TTS_SAMPLE_RATE_UI
    sample_rate_acs: int = TTS_SAMPLE_RATE_ACS
    chunk_size: int = TTS_CHUNK_SIZE
    processing_timeout: float = TTS_PROCESSING_TIMEOUT

    def to_dict(self) -> Dict[str, Any]:
        return {
            "default_voice": self.default_voice,
            "default_style": self.default_style,
            "default_rate": self.default_rate,
            "sample_rate_ui": self.sample_rate_ui,
            "sample_rate_acs": self.sample_rate_acs,
            "chunk_size": self.chunk_size,
            "processing_timeout": self.processing_timeout,
        }


@dataclass
class AIConfig:
    """Configuration for AI processing."""

    request_timeout: float = AOAI_REQUEST_TIMEOUT
    default_temperature: float = DEFAULT_TEMPERATURE
    default_max_tokens: int = DEFAULT_MAX_TOKENS

    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_timeout": self.request_timeout,
            "default_temperature": self.default_temperature,
            "default_max_tokens": self.default_max_tokens,
        }


@dataclass
class MonitoringConfig:
    """Configuration for monitoring and observability."""

    metrics_interval: int = METRICS_COLLECTION_INTERVAL
    pool_metrics_interval: int = POOL_METRICS_INTERVAL
    enable_performance_logging: bool = ENABLE_PERFORMANCE_LOGGING
    enable_tracing: bool = ENABLE_TRACING

    def to_dict(self) -> Dict[str, Any]:
        return {
            "metrics_interval": self.metrics_interval,
            "pool_metrics_interval": self.pool_metrics_interval,
            "enable_performance_logging": self.enable_performance_logging,
            "enable_tracing": self.enable_tracing,
        }


@dataclass
class SecurityConfig:
    """Configuration for security and authentication."""

    enable_auth_validation: bool = ENABLE_AUTH_VALIDATION
    allowed_origins: List[str] = field(default_factory=lambda: ALLOWED_ORIGINS.copy())
    exempt_paths: List[str] = field(default_factory=lambda: ENTRA_EXEMPT_PATHS.copy())
    enable_dtmf_validation: bool = DTMF_VALIDATION_ENABLED

    def to_dict(self) -> Dict[str, Any]:
        return {
            "enable_auth_validation": self.enable_auth_validation,
            "allowed_origins": self.allowed_origins,
            "exempt_paths": self.exempt_paths,
            "enable_dtmf_validation": self.enable_dtmf_validation,
        }


@dataclass
class RealtimeConfig:
    """Configuration for GPT-4o Realtime API integration."""

    enabled: bool = REALTIME_FEATURE_ENABLED
    endpoint: str = AZURE_OPENAI_REALTIME_ENDPOINT
    deployment: str = AZURE_OPENAI_REALTIME_DEPLOYMENT
    api_version: str = AZURE_OPENAI_REALTIME_API_VERSION
    
    # Voice and audio settings
    voice_choice: str = REALTIME_VOICE_CHOICE
    input_audio_format: str = REALTIME_INPUT_AUDIO_FORMAT
    output_audio_format: str = REALTIME_OUTPUT_AUDIO_FORMAT
    sample_rate: int = REALTIME_SAMPLE_RATE
    
    # Session configuration
    temperature: float = REALTIME_TEMPERATURE
    max_tokens: str = REALTIME_MAX_TOKENS
    default_instructions: str = REALTIME_DEFAULT_INSTRUCTIONS
    
    # Voice Activity Detection
    enable_vad: bool = REALTIME_ENABLE_VAD
    vad_threshold: float = REALTIME_VAD_THRESHOLD
    vad_prefix_padding_ms: int = REALTIME_VAD_PREFIX_PADDING_MS
    vad_silence_duration_ms: int = REALTIME_VAD_SILENCE_DURATION_MS
    
    # Transcription settings
    enable_transcription: bool = REALTIME_ENABLE_TRANSCRIPTION
    transcription_model: str = REALTIME_TRANSCRIPTION_MODEL
    
    # Function calling
    enable_function_calling: bool = REALTIME_ENABLE_FUNCTION_CALLING
    tool_choice: str = REALTIME_TOOL_CHOICE
    
    # Session management
    session_timeout_minutes: int = REALTIME_SESSION_TIMEOUT_MINUTES
    max_concurrent_sessions: int = REALTIME_MAX_CONCURRENT_SESSIONS
    
    # Integration settings
    enable_hybrid_processing: bool = REALTIME_ENABLE_HYBRID_PROCESSING
    fallback_to_existing_services: bool = REALTIME_FALLBACK_TO_EXISTING_SERVICES

    def to_dict(self) -> Dict[str, Any]:
        return {
            "enabled": self.enabled,
            "endpoint": self.endpoint,
            "deployment": self.deployment,
            "api_version": self.api_version,
            "voice_choice": self.voice_choice,
            "input_audio_format": self.input_audio_format,
            "output_audio_format": self.output_audio_format,
            "sample_rate": self.sample_rate,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "default_instructions": self.default_instructions,
            "enable_vad": self.enable_vad,
            "vad_threshold": self.vad_threshold,
            "vad_prefix_padding_ms": self.vad_prefix_padding_ms,
            "vad_silence_duration_ms": self.vad_silence_duration_ms,
            "enable_transcription": self.enable_transcription,
            "transcription_model": self.transcription_model,
            "enable_function_calling": self.enable_function_calling,
            "tool_choice": self.tool_choice,
            "session_timeout_minutes": self.session_timeout_minutes,
            "max_concurrent_sessions": self.max_concurrent_sessions,
            "enable_hybrid_processing": self.enable_hybrid_processing,
            "fallback_to_existing_services": self.fallback_to_existing_services,
        }

    def get_session_config(self) -> Dict[str, Any]:
        """Get session configuration for GPT-4o Realtime API."""
        config = {
            "modalities": ["text", "audio"],
            "instructions": self.default_instructions,
            "voice": self.voice_choice,
            "input_audio_format": self.input_audio_format,
            "output_audio_format": self.output_audio_format,
            "temperature": self.temperature,
            "max_response_output_tokens": self.max_tokens,
            "tool_choice": self.tool_choice,
            "tools": []  # Will be populated by function registry
        }
        
        if self.enable_vad:
            config["turn_detection"] = {
                "type": "server_vad",
                "threshold": self.vad_threshold,
                "prefix_padding_ms": self.vad_prefix_padding_ms,
                "silence_duration_ms": self.vad_silence_duration_ms
            }
        
        if self.enable_transcription:
            config["input_audio_transcription"] = {
                "model": self.transcription_model
            }
        
        return config


@dataclass
class AppConfig:
    """Complete application configuration."""

    speech_pools: SpeechPoolConfig = field(default_factory=SpeechPoolConfig)
    connections: ConnectionConfig = field(default_factory=ConnectionConfig)
    sessions: SessionConfig = field(default_factory=SessionConfig)
    voice: VoiceConfig = field(default_factory=VoiceConfig)
    ai: AIConfig = field(default_factory=AIConfig)
    monitoring: MonitoringConfig = field(default_factory=MonitoringConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)
    realtime: RealtimeConfig = field(default_factory=RealtimeConfig)

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary for serialization."""
        return {
            "speech_pools": self.speech_pools.to_dict(),
            "connections": self.connections.to_dict(),
            "sessions": self.sessions.to_dict(),
            "voice": self.voice.to_dict(),
            "ai": self.ai.to_dict(),
            "monitoring": self.monitoring.to_dict(),
            "security": self.security.to_dict(),
            "realtime": self.realtime.to_dict(),
        }

    def validate(self) -> Dict[str, Any]:
        """Validate configuration and return validation results."""
        issues = []
        warnings = []

        # Validate speech pools
        if self.speech_pools.tts_pool_size < 1:
            issues.append("TTS pool size must be at least 1")
        elif self.speech_pools.tts_pool_size < 10:
            warnings.append(
                f"TTS pool size ({self.speech_pools.tts_pool_size}) is quite low"
            )

        if self.speech_pools.stt_pool_size < 1:
            issues.append("STT pool size must be at least 1")
        elif self.speech_pools.stt_pool_size < 10:
            warnings.append(
                f"STT pool size ({self.speech_pools.stt_pool_size}) is quite low"
            )

        # Validate connections
        if self.connections.max_connections < 1:
            issues.append("Max connections must be at least 1")
        elif self.connections.max_connections > 1000:
            warnings.append(
                f"Max connections ({self.connections.max_connections}) is very high"
            )

        # Validate pool capacity vs connections
        total_pool_capacity = (
            self.speech_pools.tts_pool_size + self.speech_pools.stt_pool_size
        )
        if self.connections.max_connections > total_pool_capacity:
            warnings.append(
                f"Connection limit ({self.connections.max_connections}) exceeds total pool capacity ({total_pool_capacity})"
            )

        # Validate realtime configuration
        if self.realtime.enabled:
            if not self.realtime.endpoint:
                issues.append("Realtime endpoint is required when realtime is enabled")
            if not self.realtime.deployment:
                issues.append("Realtime deployment is required when realtime is enabled")
            if self.realtime.max_concurrent_sessions > self.connections.max_connections:
                warnings.append(
                    f"Realtime max sessions ({self.realtime.max_concurrent_sessions}) exceeds max connections ({self.connections.max_connections})"
                )

        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "warnings": warnings,
            "config_summary": {
                "phase": "Phase 1"
                if self.connections.max_connections <= 200
                else "Phase 2+",
                "tts_pool": self.speech_pools.tts_pool_size,
                "stt_pool": self.speech_pools.stt_pool_size,
                "max_connections": self.connections.max_connections,
                "estimated_capacity": f"{min(self.speech_pools.tts_pool_size, self.speech_pools.stt_pool_size)} concurrent sessions",
            },
        }

    def get_capacity_info(self) -> Dict[str, Any]:
        """Get capacity planning information."""
        return {
            "speech_pools": {
                "tts_capacity": self.speech_pools.tts_pool_size,
                "stt_capacity": self.speech_pools.stt_pool_size,
                "bottleneck": "TTS"
                if self.speech_pools.tts_pool_size < self.speech_pools.stt_pool_size
                else "STT",
                "effective_capacity": min(
                    self.speech_pools.tts_pool_size, self.speech_pools.stt_pool_size
                ),
            },
            "connections": {
                "max_websocket_connections": self.connections.max_connections,
                "queue_size": self.connections.queue_size,
                "limits_enabled": self.connections.enable_limits,
            },
            "phase_assessment": {
                "current_phase": "Phase 1"
                if self.connections.max_connections <= 200
                else "Phase 2+",
                "ready_for_scale": self.connections.max_connections >= 100
                and self.speech_pools.tts_pool_size >= 50,
                "recommendations": self._get_recommendations(),
            },
        }

    def _get_recommendations(self) -> List[str]:
        """Get configuration recommendations."""
        recommendations = []

        if self.speech_pools.tts_pool_size < 50:
            recommendations.append(
                f"Consider increasing TTS pool to 50+ (currently {self.speech_pools.tts_pool_size})"
            )

        if self.speech_pools.stt_pool_size < 50:
            recommendations.append(
                f"Consider increasing STT pool to 50+ (currently {self.speech_pools.stt_pool_size})"
            )

        if self.connections.max_connections < 200:
            recommendations.append(
                f"For Phase 1, consider max connections of 200 (currently {self.connections.max_connections})"
            )

        if not self.connections.enable_limits:
            recommendations.append("Enable connection limits for production deployment")

        if not self.monitoring.enable_tracing:
            recommendations.append("Enable tracing for better observability")

        return recommendations
