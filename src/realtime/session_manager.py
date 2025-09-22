"""
Realtime Session Manager

Coordinates GPT-4o Realtime sessions with existing session management infrastructure.
Maintains compatibility with current ACS call management and provides unified session tracking.
"""

from typing import Dict, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

from utils.ml_logging import get_logger
from src.pools.session_manager import ThreadSafeSessionManager
from src.pools.connection_manager import ThreadSafeConnectionManager

logger = get_logger(__name__)


@dataclass
class RealtimeSessionInfo:
    """Information about an active realtime session."""
    session_id: str
    call_connection_id: str
    created_at: datetime
    gpt4o_deployment: str
    voice_mode: str = "alloy"
    status: str = "active"
    conversation_items: int = 0
    function_calls_made: int = 0
    last_activity: datetime = field(default_factory=datetime.utcnow)


class RealtimeSessionManager:
    """
    Manages GPT-4o Realtime sessions in coordination with existing infrastructure.
    
    This class extends the existing session management capabilities to include
    real-time sessions while maintaining compatibility with current ACS flows.
    """
    
    def __init__(
        self,
        conn_manager: ThreadSafeConnectionManager,
        session_manager: ThreadSafeSessionManager,
    ):
        """
        Initialize the realtime session manager.
        
        Args:
            conn_manager: Existing connection manager instance
            session_manager: Existing session manager instance
        """
        self.conn_manager = conn_manager
        self.session_manager = session_manager
        
        # Realtime-specific session tracking
        self.realtime_sessions: Dict[str, RealtimeSessionInfo] = {}
        self.call_to_realtime_map: Dict[str, str] = {}  # call_id -> session_id
        
        logger.info("Realtime Session Manager initialized")
    
    async def create_realtime_session(
        self,
        call_connection_id: str,
        gpt4o_deployment: str,
        voice_mode: str = "alloy",
        session_config: Optional[Dict[str, Any]] = None
    ) -> RealtimeSessionInfo:
        """
        Create a new realtime session linked to an existing call.
        
        Args:
            call_connection_id: ACS call connection ID for correlation
            gpt4o_deployment: GPT-4o deployment name being used
            voice_mode: Voice selection (alloy, echo, shimmer)
            session_config: Optional session configuration
            
        Returns:
            RealtimeSessionInfo for the created session
        """
        # Generate unique session ID
        session_id = f"realtime_{call_connection_id}_{int(datetime.utcnow().timestamp())}"
        
        # Create session info
        session_info = RealtimeSessionInfo(
            session_id=session_id,
            call_connection_id=call_connection_id,
            created_at=datetime.utcnow(),
            gpt4o_deployment=gpt4o_deployment,
            voice_mode=voice_mode,
        )
        
        # Store in tracking dictionaries
        self.realtime_sessions[session_id] = session_info
        self.call_to_realtime_map[call_connection_id] = session_id
        
        # Coordinate with existing session manager if call exists
        if self.session_manager.has_session(call_connection_id):
            logger.info(f"Linking realtime session {session_id} to existing call {call_connection_id}")
            # Could add realtime session info to existing session metadata
        else:
            logger.info(f"Created standalone realtime session {session_id}")
        
        logger.info(f"Created realtime session {session_id} for call {call_connection_id}")
        return session_info
    
    async def get_realtime_session(self, session_id: str) -> Optional[RealtimeSessionInfo]:
        """Get realtime session info by session ID."""
        return self.realtime_sessions.get(session_id)
    
    async def get_realtime_session_by_call(self, call_connection_id: str) -> Optional[RealtimeSessionInfo]:
        """Get realtime session info by call connection ID."""
        session_id = self.call_to_realtime_map.get(call_connection_id)
        if session_id:
            return self.realtime_sessions.get(session_id)
        return None
    
    async def update_session_activity(self, session_id: str, activity_type: str = "message") -> None:
        """Update last activity timestamp for a session."""
        if session_id in self.realtime_sessions:
            session_info = self.realtime_sessions[session_id]
            session_info.last_activity = datetime.utcnow()
            
            # Increment counters based on activity type
            if activity_type == "conversation_item":
                session_info.conversation_items += 1
            elif activity_type == "function_call":
                session_info.function_calls_made += 1
    
    async def end_realtime_session(self, session_id: str) -> bool:
        """
        End a realtime session and clean up tracking.
        
        Args:
            session_id: Session ID to end
            
        Returns:
            True if session was found and ended, False otherwise
        """
        if session_id not in self.realtime_sessions:
            logger.warning(f"Attempted to end non-existent session {session_id}")
            return False
        
        session_info = self.realtime_sessions[session_id]
        call_connection_id = session_info.call_connection_id
        
        # Update status
        session_info.status = "ended"
        
        # Remove from active tracking
        del self.realtime_sessions[session_id]
        if call_connection_id in self.call_to_realtime_map:
            del self.call_to_realtime_map[call_connection_id]
        
        logger.info(f"Ended realtime session {session_id} for call {call_connection_id}")
        return True
    
    async def sync_with_acs_session(self, call_connection_id: str) -> None:
        """
        Synchronize realtime session state with ACS call session.
        
        This method ensures that realtime sessions are properly coordinated
        with existing ACS call lifecycle events.
        """
        # Check if we have a realtime session for this call
        realtime_session = await self.get_realtime_session_by_call(call_connection_id)
        
        if realtime_session:
            # Check if the ACS call is still active
            if not self.session_manager.has_session(call_connection_id):
                logger.info(f"ACS call {call_connection_id} ended, cleaning up realtime session")
                await self.end_realtime_session(realtime_session.session_id)
            else:
                logger.debug(f"Realtime session {realtime_session.session_id} synced with active ACS call")
    
    def get_active_sessions_count(self) -> int:
        """Get count of active realtime sessions."""
        return len([s for s in self.realtime_sessions.values() if s.status == "active"])
    
    def get_sessions_for_call(self, call_connection_id: str) -> Dict[str, Any]:
        """
        Get comprehensive session information for a call.
        
        Returns both ACS session info (if available) and realtime session info.
        """
        result = {
            "call_connection_id": call_connection_id,
            "has_acs_session": self.session_manager.has_session(call_connection_id),
            "has_realtime_session": call_connection_id in self.call_to_realtime_map,
            "realtime_session": None
        }
        
        # Add realtime session details if available
        if result["has_realtime_session"]:
            session_id = self.call_to_realtime_map[call_connection_id]
            result["realtime_session"] = self.realtime_sessions.get(session_id)
        
        # Add ACS session details if available
        if result["has_acs_session"]:
            # Could integrate with existing session manager to get ACS session details
            result["acs_session"] = {"status": "active"}  # Placeholder
        
        return result
    
    async def cleanup_stale_sessions(self, max_age_minutes: int = 60) -> int:
        """
        Clean up stale realtime sessions.
        
        Args:
            max_age_minutes: Maximum age in minutes before session is considered stale
            
        Returns:
            Number of sessions cleaned up
        """
        cutoff_time = datetime.utcnow().timestamp() - (max_age_minutes * 60)
        stale_sessions = []
        
        for session_id, session_info in self.realtime_sessions.items():
            if session_info.last_activity.timestamp() < cutoff_time:
                stale_sessions.append(session_id)
        
        cleanup_count = 0
        for session_id in stale_sessions:
            if await self.end_realtime_session(session_id):
                cleanup_count += 1
        
        if cleanup_count > 0:
            logger.info(f"Cleaned up {cleanup_count} stale realtime sessions")
        
        return cleanup_count