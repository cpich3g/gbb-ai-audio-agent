"""
GPT-4o Realtime API Router

FastAPI router for WebSocket endpoints and HTTP management APIs.
Integrates with existing authentication and provides real-time voice capabilities.
"""

from datetime import datetime
from typing import Optional, Dict, Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from config.app_config import AppConfig
from utils.ml_logging import get_logger
from opentelemetry import trace

from .schemas import (
    RealtimeConnectionRequest,
    RealtimeConnectionInfo,
    RealtimeSessionStatus,
    RealtimeSessionListResponse,
    RealtimeHealthResponse,
    RealtimeCapabilitiesResponse,
    RealtimeErrorResponse,
    RealtimeVoice,
    AudioFormat,
)

logger = get_logger(__name__)
tracer = trace.get_tracer(__name__)

# Create router with prefix and tags
realtime_router = APIRouter(
    prefix="/realtime",
    tags=["GPT-4o Realtime API"],
    responses={
        404: {"description": "Not found"},
        500: {"description": "Internal server error"},
    }
)


# =============================================================================
# Dependency Injection
# =============================================================================

def get_app_config() -> AppConfig:
    """Get application configuration."""
    return AppConfig()


def get_realtime_manager(request: Request):
    """Get realtime manager from app state."""
    return getattr(request.app.state, "realtime_manager", None)


def get_realtime_session_manager(request: Request):
    """Get realtime session manager from app state."""
    return getattr(request.app.state, "realtime_session_manager", None)


def validate_realtime_enabled(app_config: AppConfig = Depends(get_app_config)):
    """Validate that realtime features are enabled."""
    if not app_config.realtime.enabled:
        raise HTTPException(
            status_code=503,
            detail="GPT-4o Realtime API features are currently disabled"
        )
    return True


# =============================================================================
# WebSocket Endpoints
# =============================================================================

@realtime_router.websocket("/websocket")
async def realtime_websocket_endpoint(
    websocket: WebSocket,
    call_connection_id: str = Query(..., description="ACS call connection ID for correlation"),
    deployment: str = Query("gpt-4o-realtime-preview", description="GPT-4o deployment name"),
    voice: RealtimeVoice = Query(RealtimeVoice.ALLOY, description="Voice selection"),
    enable_vad: bool = Query(True, description="Enable voice activity detection"),
    enable_transcription: bool = Query(True, description="Enable input audio transcription"),
    app_config: AppConfig = Depends(get_app_config),
    _: bool = Depends(validate_realtime_enabled)
):
    """
    WebSocket endpoint for GPT-4o Realtime API integration.
    
    Establishes a real-time voice interaction session that:
    - Connects to Azure OpenAI GPT-4o Realtime API
    - Handles bidirectional audio and text streaming
    - Supports function calling with existing tools
    - Integrates with existing session management
    
    Query Parameters:
    - call_connection_id: Correlation ID from existing ACS call
    - deployment: GPT-4o realtime deployment name
    - voice: Voice selection (alloy, echo, shimmer, etc.)
    - enable_vad: Enable server-side voice activity detection
    - enable_transcription: Enable input audio transcription
    """
    with tracer.start_as_current_span(
        "gpt4o.realtime.websocket_connection",
        attributes={
            "rt.call.connection_id": call_connection_id,
            "gpt4o.deployment": deployment,
            "gpt4o.voice": voice.value,
            "rt.vad_enabled": enable_vad,
            "rt.transcription_enabled": enable_transcription,
        }
    ) as span:
        
        logger.info(f"Realtime WebSocket connection request for call {call_connection_id}")
        
        try:
            # Get realtime manager from app state
            realtime_manager = getattr(websocket.app.state, "realtime_manager", None)
            if not realtime_manager:
                await websocket.accept()
                await websocket.send_json({
                    "error": "GPT-4o Realtime API is not available",
                    "type": "error",
                    "details": "Realtime manager not initialized or disabled"
                })
                await websocket.close(code=1011, reason="Service not available")
                return
            
            # Handle the WebSocket connection
            await realtime_manager.handle_client_websocket(
                websocket=websocket,
                call_connection_id=call_connection_id,
                # Could pass custom event handler here
            )
            
            span.set_attribute("rt.websocket.success", True)
            logger.info(f"Realtime WebSocket session completed for call {call_connection_id}")
            
        except WebSocketDisconnect:
            span.set_attribute("rt.websocket.disconnected", True)
            logger.info(f"Client disconnected from realtime session for call {call_connection_id}")
            
        except Exception as e:
            span.record_exception(e)
            span.set_attribute("rt.websocket.success", False)
            logger.error(f"Realtime WebSocket error for call {call_connection_id}: {e}")
            
            if websocket.client_state.CONNECTED:
                try:
                    await websocket.close(code=1011, reason=f"Server error: {str(e)}")
                except:
                    pass  # Connection might already be closed


# =============================================================================
# HTTP Management Endpoints
# =============================================================================

@realtime_router.get("/health", response_model=RealtimeHealthResponse)
async def get_realtime_health(
    request: Request,
    app_config: AppConfig = Depends(get_app_config)
) -> RealtimeHealthResponse:
    """
    Get health status of GPT-4o Realtime API integration.
    
    Returns information about:
    - Service availability and configuration
    - Active session count
    - Endpoint connectivity status
    """
    # Get actual session count from session manager
    active_sessions = 0
    realtime_session_manager = getattr(request.app.state, "realtime_session_manager", None)
    if realtime_session_manager:
        active_sessions = realtime_session_manager.get_active_sessions_count()
    
    return RealtimeHealthResponse(
        status="healthy" if app_config.realtime.enabled else "disabled",
        realtime_enabled=app_config.realtime.enabled,
        endpoint_configured=bool(app_config.realtime.endpoint),
        active_sessions=active_sessions,
        max_sessions=app_config.realtime.max_concurrent_sessions,
        deployment=app_config.realtime.deployment,
        last_check=datetime.utcnow()
    )


@realtime_router.get("/capabilities", response_model=RealtimeCapabilitiesResponse)
async def get_realtime_capabilities(
    app_config: AppConfig = Depends(get_app_config)
) -> RealtimeCapabilitiesResponse:
    """
    Get capabilities and configuration information for GPT-4o Realtime API.
    
    Returns:
    - Supported voices and audio formats
    - Feature availability
    - Configuration limits
    """
    return RealtimeCapabilitiesResponse(
        enabled=app_config.realtime.enabled,
        endpoint=app_config.realtime.endpoint,
        deployment=app_config.realtime.deployment,
        supported_voices=list(RealtimeVoice),
        supported_formats=list(AudioFormat),
        max_concurrent_sessions=app_config.realtime.max_concurrent_sessions,
        features={
            "voice_activity_detection": app_config.realtime.enable_vad,
            "audio_transcription": app_config.realtime.enable_transcription,
            "function_calling": app_config.realtime.enable_function_calling,
            "hybrid_processing": app_config.realtime.enable_hybrid_processing,
            "fallback_services": app_config.realtime.fallback_to_existing_services,
        }
    )


@realtime_router.get("/sessions", response_model=RealtimeSessionListResponse)
async def list_realtime_sessions(
    call_connection_id: Optional[str] = Query(None, description="Filter by call connection ID"),
    status: Optional[str] = Query(None, description="Filter by session status"),
    app_config: AppConfig = Depends(get_app_config),
    _: bool = Depends(validate_realtime_enabled)
) -> RealtimeSessionListResponse:
    """
    List active realtime sessions with optional filtering.
    
    Query Parameters:
    - call_connection_id: Filter sessions for specific call
    - status: Filter by session status (active, ended, error)
    """
    # Placeholder implementation - will be updated during integration
    return RealtimeSessionListResponse(
        sessions=[],  # Will be populated from session manager
        total_count=0,
        active_count=0
    )


@realtime_router.get("/sessions/{session_id}", response_model=RealtimeSessionStatus)
async def get_realtime_session(
    session_id: str,
    app_config: AppConfig = Depends(get_app_config),
    _: bool = Depends(validate_realtime_enabled)
) -> RealtimeSessionStatus:
    """
    Get detailed information about a specific realtime session.
    
    Path Parameters:
    - session_id: The realtime session identifier
    """
    # Placeholder implementation - will be updated during integration
    raise HTTPException(
        status_code=404,
        detail=f"Realtime session {session_id} not found"
    )


@realtime_router.delete("/sessions/{session_id}")
async def end_realtime_session(
    session_id: str,
    app_config: AppConfig = Depends(get_app_config),
    _: bool = Depends(validate_realtime_enabled)
) -> JSONResponse:
    """
    End a specific realtime session.
    
    Path Parameters:
    - session_id: The realtime session identifier to end
    """
    # Placeholder implementation - will be updated during integration
    return JSONResponse(
        content={
            "message": f"Session {session_id} termination requested",
            "session_id": session_id
        },
        status_code=202
    )


@realtime_router.post("/sessions/{session_id}/interrupt")
async def interrupt_realtime_session(
    session_id: str,
    app_config: AppConfig = Depends(get_app_config),
    _: bool = Depends(validate_realtime_enabled)
) -> JSONResponse:
    """
    Interrupt ongoing response in a realtime session.
    
    Path Parameters:
    - session_id: The realtime session identifier
    """
    # Placeholder implementation - will be updated during integration
    return JSONResponse(
        content={
            "message": f"Interrupt signal sent to session {session_id}",
            "session_id": session_id
        },
        status_code=200
    )


# =============================================================================
# Configuration Endpoints
# =============================================================================

@realtime_router.get("/config")
async def get_realtime_config(
    app_config: AppConfig = Depends(get_app_config)
) -> Dict[str, Any]:
    """
    Get current realtime configuration (sanitized for client consumption).
    
    Returns configuration without sensitive information like API keys.
    """
    config = app_config.realtime.to_dict()
    
    # Remove sensitive information
    sanitized_config = {k: v for k, v in config.items() 
                       if not k.lower().endswith(("key", "secret", "token"))}
    
    # Add runtime information
    sanitized_config.update({
        "runtime_info": {
            "config_loaded_at": datetime.utcnow().isoformat(),
            "effective_endpoint": bool(app_config.realtime.endpoint),
            "effective_deployment": bool(app_config.realtime.deployment),
        }
    })
    
    return sanitized_config


# =============================================================================
# Error Handlers
# =============================================================================

@realtime_router.exception_handler(Exception)
async def realtime_exception_handler(request, exc):
    """Global exception handler for realtime endpoints."""
    logger.error(f"Realtime API error: {exc}")
    
    return JSONResponse(
        status_code=500,
        content=RealtimeErrorResponse(
            error=str(exc),
            error_code="REALTIME_INTERNAL_ERROR",
            timestamp=datetime.utcnow()
        ).dict()
    )