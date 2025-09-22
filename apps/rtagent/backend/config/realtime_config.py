"""
GPT-4o Realtime Configuration
============================

Configuration settings for GPT-4o Realtime API integration.
"""

import os
from typing import Union, List

# ==============================================================================
# GPT-4o Realtime API Configuration
# ==============================================================================

# Azure OpenAI Realtime endpoint and deployment
AZURE_OPENAI_REALTIME_ENDPOINT = os.getenv("AZURE_OPENAI_REALTIME_ENDPOINT", 
                                          os.getenv("AZURE_OPENAI_ENDPOINT", ""))
AZURE_OPENAI_REALTIME_DEPLOYMENT = os.getenv("AZURE_OPENAI_REALTIME_DEPLOYMENT", 
                                            "gpt-4o-realtime-preview")
AZURE_OPENAI_REALTIME_API_VERSION = os.getenv("AZURE_OPENAI_REALTIME_API_VERSION", 
                                             "2025-04-01-preview")
AZURE_OPENAI_REALTIME_API_KEY = os.getenv("AZURE_OPENAI_REALTIME_API_KEY",
                                         os.getenv("AZURE_OPENAI_KEY", ""))

# Voice and audio configuration
REALTIME_VOICE_CHOICE = os.getenv("REALTIME_VOICE_CHOICE", "alloy")  # alloy, echo, shimmer, ash, ballad, coral, sage, verse
REALTIME_INPUT_AUDIO_FORMAT = os.getenv("REALTIME_INPUT_AUDIO_FORMAT", "pcm16")
REALTIME_OUTPUT_AUDIO_FORMAT = os.getenv("REALTIME_OUTPUT_AUDIO_FORMAT", "pcm16")
REALTIME_SAMPLE_RATE = int(os.getenv("REALTIME_SAMPLE_RATE", "24000"))

# Session configuration
REALTIME_TEMPERATURE = float(os.getenv("REALTIME_TEMPERATURE", "0.8"))
REALTIME_MAX_TOKENS = os.getenv("REALTIME_MAX_TOKENS", "inf")  # "inf" or integer
REALTIME_MODALITIES = os.getenv("REALTIME_MODALITIES", "text,audio").split(",")

# Voice Activity Detection (VAD) settings
REALTIME_ENABLE_VAD = os.getenv("REALTIME_ENABLE_VAD", "true").lower() == "true"
REALTIME_VAD_THRESHOLD = float(os.getenv("REALTIME_VAD_THRESHOLD", "0.5"))
REALTIME_VAD_PREFIX_PADDING_MS = int(os.getenv("REALTIME_VAD_PREFIX_PADDING_MS", "300"))
REALTIME_VAD_SILENCE_DURATION_MS = int(os.getenv("REALTIME_VAD_SILENCE_DURATION_MS", "300"))

# Audio transcription settings
REALTIME_ENABLE_TRANSCRIPTION = os.getenv("REALTIME_ENABLE_TRANSCRIPTION", "true").lower() == "true"
REALTIME_TRANSCRIPTION_MODEL = os.getenv("REALTIME_TRANSCRIPTION_MODEL", "whisper-1")

# Function calling configuration
REALTIME_TOOL_CHOICE = os.getenv("REALTIME_TOOL_CHOICE", "auto")  # auto, none, required, or specific function
REALTIME_ENABLE_FUNCTION_CALLING = os.getenv("REALTIME_ENABLE_FUNCTION_CALLING", "true").lower() == "true"

# Session management
REALTIME_SESSION_TIMEOUT_MINUTES = int(os.getenv("REALTIME_SESSION_TIMEOUT_MINUTES", "30"))
REALTIME_MAX_CONCURRENT_SESSIONS = int(os.getenv("REALTIME_MAX_CONCURRENT_SESSIONS", "50"))
REALTIME_CLEANUP_INTERVAL_MINUTES = int(os.getenv("REALTIME_CLEANUP_INTERVAL_MINUTES", "5"))

# Integration settings
REALTIME_ENABLE_HYBRID_PROCESSING = os.getenv("REALTIME_ENABLE_HYBRID_PROCESSING", "false").lower() == "true"
REALTIME_FALLBACK_TO_EXISTING_SERVICES = os.getenv("REALTIME_FALLBACK_TO_EXISTING_SERVICES", "true").lower() == "true"
REALTIME_COORDINATE_WITH_ACS = os.getenv("REALTIME_COORDINATE_WITH_ACS", "true").lower() == "true"

# Performance and monitoring
REALTIME_ENABLE_METRICS = os.getenv("REALTIME_ENABLE_METRICS", "true").lower() == "true"
REALTIME_ENABLE_DETAILED_TRACING = os.getenv("REALTIME_ENABLE_DETAILED_TRACING", "false").lower() == "true"
REALTIME_CONNECTION_TIMEOUT_SECONDS = int(os.getenv("REALTIME_CONNECTION_TIMEOUT_SECONDS", "30"))
REALTIME_WEBSOCKET_PING_INTERVAL = int(os.getenv("REALTIME_WEBSOCKET_PING_INTERVAL", "30"))

# Feature flags
REALTIME_FEATURE_ENABLED = os.getenv("REALTIME_FEATURE_ENABLED", "true").lower() == "true"
REALTIME_DEBUG_MODE = os.getenv("REALTIME_DEBUG_MODE", "false").lower() == "true"
REALTIME_LOG_AUDIO_EVENTS = os.getenv("REALTIME_LOG_AUDIO_EVENTS", "false").lower() == "true"
REALTIME_LOG_FUNCTION_CALLS = os.getenv("REALTIME_LOG_FUNCTION_CALLS", "true").lower() == "true"

# Default system instructions for realtime sessions
REALTIME_DEFAULT_INSTRUCTIONS = os.getenv("REALTIME_DEFAULT_INSTRUCTIONS", 
    "You are a helpful AI assistant integrated with Azure services. "
    "Keep responses concise and natural for voice interaction. "
    "When using tools, provide clear verbal feedback about actions taken. "
    "Prioritize clarity and brevity in your spoken responses."
)

# Security settings
REALTIME_REQUIRE_AUTHENTICATION = os.getenv("REALTIME_REQUIRE_AUTHENTICATION", "true").lower() == "true"
REALTIME_ALLOWED_ORIGINS = os.getenv("REALTIME_ALLOWED_ORIGINS", "*").split(",")
REALTIME_RATE_LIMIT_ENABLED = os.getenv("REALTIME_RATE_LIMIT_ENABLED", "true").lower() == "true"
REALTIME_RATE_LIMIT_REQUESTS_PER_MINUTE = int(os.getenv("REALTIME_RATE_LIMIT_REQUESTS_PER_MINUTE", "60"))

# ==============================================================================
# VALIDATION HELPERS
# ==============================================================================

def validate_realtime_voice_choice(voice: str) -> bool:
    """Validate voice choice is supported."""
    supported_voices = ["alloy", "echo", "shimmer", "ash", "ballad", "coral", "sage", "verse"]
    return voice.lower() in supported_voices

def validate_realtime_modalities(modalities: List[str]) -> bool:
    """Validate modalities are supported."""
    supported_modalities = ["text", "audio"]
    return all(modality in supported_modalities for modality in modalities)

def validate_realtime_tool_choice(tool_choice: str) -> bool:
    """Validate tool choice configuration."""
    valid_choices = ["auto", "none", "required"]
    return tool_choice in valid_choices or tool_choice.startswith("function:")

def get_realtime_config_summary() -> dict:
    """Get a summary of realtime configuration for debugging."""
    return {
        "enabled": REALTIME_FEATURE_ENABLED,
        "endpoint": AZURE_OPENAI_REALTIME_ENDPOINT,
        "deployment": AZURE_OPENAI_REALTIME_DEPLOYMENT,
        "voice": REALTIME_VOICE_CHOICE,
        "vad_enabled": REALTIME_ENABLE_VAD,
        "transcription_enabled": REALTIME_ENABLE_TRANSCRIPTION,
        "function_calling_enabled": REALTIME_ENABLE_FUNCTION_CALLING,
        "max_sessions": REALTIME_MAX_CONCURRENT_SESSIONS,
        "hybrid_processing": REALTIME_ENABLE_HYBRID_PROCESSING,
        "authentication_required": REALTIME_REQUIRE_AUTHENTICATION,
        "debug_mode": REALTIME_DEBUG_MODE,
    }