"""
GPT-4o Realtime API Routes

WebSocket endpoints for real-time voice interaction using Azure OpenAI's
GPT-4o Realtime API. Integrates with existing authentication and session management.
"""

from .router import realtime_router
from .schemas import *

__all__ = ["realtime_router"]