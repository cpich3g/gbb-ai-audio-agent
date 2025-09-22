"""
Realtime Event Handlers

Processes GPT-4o Realtime API events and manages message flow.
Integrates with existing function calling infrastructure and provides
extensible event handling for real-time voice interactions.
"""

import json
from typing import Dict, Any, Optional, Callable, List
from enum import Enum
from dataclasses import dataclass

from utils.ml_logging import get_logger
from opentelemetry import trace
from opentelemetry.trace import SpanKind

logger = get_logger(__name__)
tracer = trace.get_tracer(__name__)


class RealtimeEventType(Enum):
    """GPT-4o Realtime API event types."""
    # Session events
    SESSION_CREATED = "session.created"
    SESSION_UPDATED = "session.updated"
    
    # Conversation events
    CONVERSATION_CREATED = "conversation.created"
    CONVERSATION_ITEM_CREATED = "conversation.item.created"
    
    # Input audio events
    INPUT_AUDIO_BUFFER_SPEECH_STARTED = "input_audio_buffer.speech_started"
    INPUT_AUDIO_BUFFER_SPEECH_STOPPED = "input_audio_buffer.speech_stopped"
    INPUT_AUDIO_BUFFER_COMMITTED = "input_audio_buffer.committed"
    INPUT_AUDIO_TRANSCRIPTION_COMPLETED = "conversation.item.input_audio_transcription.completed"
    
    # Response events
    RESPONSE_CREATED = "response.created"
    RESPONSE_DONE = "response.done"
    RESPONSE_AUDIO_DELTA = "response.audio.delta"
    RESPONSE_AUDIO_DONE = "response.audio.done"
    RESPONSE_TEXT_DELTA = "response.text.delta"
    RESPONSE_TEXT_DONE = "response.text.done"
    
    # Function calling events
    RESPONSE_FUNCTION_CALL_ARGS_DELTA = "response.function_call_arguments.delta"
    RESPONSE_FUNCTION_CALL_ARGS_DONE = "response.function_call_arguments.done"
    RESPONSE_OUTPUT_ITEM_DONE = "response.output_item.done"
    
    # Error events
    ERROR = "error"


@dataclass
class RealtimeEvent:
    """Represents a GPT-4o Realtime API event."""
    event_type: RealtimeEventType
    data: Dict[str, Any]
    session_id: str
    timestamp: float
    event_id: Optional[str] = None


class RealtimeEventHandler:
    """
    Handles events from GPT-4o Realtime API.
    
    Provides extensible event processing with hooks for custom logic,
    function calling integration, and coordination with existing services.
    """
    
    def __init__(self):
        """Initialize the event handler with default processors."""
        self.event_processors: Dict[RealtimeEventType, List[Callable]] = {}
        self.function_registry: Optional["RealtimeFunctionRegistry"] = None
        self.session_manager: Optional["RealtimeSessionManager"] = None
        
        # Register default event processors
        self._register_default_processors()
        
        logger.info("Realtime Event Handler initialized")
    
    def set_function_registry(self, registry: "RealtimeFunctionRegistry") -> None:
        """Set the function registry for handling function calls."""
        self.function_registry = registry
        logger.info("Function registry configured for realtime events")
    
    def set_session_manager(self, manager: "RealtimeSessionManager") -> None:
        """Set the session manager for session coordination."""
        self.session_manager = manager
        logger.info("Session manager configured for realtime events")
    
    def register_processor(self, event_type: RealtimeEventType, processor: Callable) -> None:
        """
        Register a custom event processor.
        
        Args:
            event_type: The event type to process
            processor: Async function that takes (event: RealtimeEvent, session) -> Optional[Dict]
        """
        if event_type not in self.event_processors:
            self.event_processors[event_type] = []
        self.event_processors[event_type].append(processor)
        logger.debug(f"Registered processor for {event_type.value}")
    
    async def process_event(
        self, 
        event_data: Dict[str, Any], 
        session: "RealtimeSession"
    ) -> Optional[Dict[str, Any]]:
        """
        Process a GPT-4o Realtime API event.
        
        Args:
            event_data: Raw event data from GPT-4o API
            session: The realtime session instance
            
        Returns:
            Optional modified event data to forward to client
        """
        import time
        
        # Parse event type
        event_type_str = event_data.get("type", "unknown")
        try:
            event_type = RealtimeEventType(event_type_str)
        except ValueError:
            logger.warning(f"Unknown event type: {event_type_str}")
            return event_data  # Forward unknown events unchanged
        
        # Create event object
        event = RealtimeEvent(
            event_type=event_type,
            data=event_data,
            session_id=session.session_id,
            timestamp=time.time(),
            event_id=event_data.get("event_id")
        )
        
        with tracer.start_as_current_span(
            f"gpt4o.realtime.event.{event_type.value}",
            kind=SpanKind.INTERNAL,
            attributes={
                "rt.event.type": event_type.value,
                "rt.session.id": session.session_id,
                "rt.call.connection_id": session.call_connection_id,
            }
        ) as span:
            try:
                # Update session activity
                if self.session_manager:
                    activity_type = self._get_activity_type(event_type)
                    await self.session_manager.update_session_activity(
                        session.session_id, activity_type
                    )
                
                # Process with registered processors
                modified_data = event_data
                if event_type in self.event_processors:
                    for processor in self.event_processors[event_type]:
                        result = await processor(event, session)
                        if result is not None:
                            modified_data = result
                
                span.set_attribute("rt.event.processed", True)
                return modified_data
                
            except Exception as e:
                span.record_exception(e)
                span.set_attribute("rt.event.processed", False)
                logger.error(f"Error processing event {event_type.value}: {e}")
                return event_data  # Return original data on error
    
    def _get_activity_type(self, event_type: RealtimeEventType) -> str:
        """Map event type to activity type for session tracking."""
        if event_type in [
            RealtimeEventType.CONVERSATION_ITEM_CREATED,
            RealtimeEventType.RESPONSE_DONE
        ]:
            return "conversation_item"
        elif event_type in [
            RealtimeEventType.RESPONSE_FUNCTION_CALL_ARGS_DONE,
            RealtimeEventType.RESPONSE_OUTPUT_ITEM_DONE
        ]:
            return "function_call"
        else:
            return "message"
    
    def _register_default_processors(self) -> None:
        """Register default event processors."""
        # Session management
        self.register_processor(RealtimeEventType.SESSION_CREATED, self._handle_session_created)
        self.register_processor(RealtimeEventType.SESSION_UPDATED, self._handle_session_updated)
        
        # Audio processing
        self.register_processor(RealtimeEventType.INPUT_AUDIO_BUFFER_SPEECH_STARTED, self._handle_speech_started)
        self.register_processor(RealtimeEventType.INPUT_AUDIO_BUFFER_SPEECH_STOPPED, self._handle_speech_stopped)
        self.register_processor(RealtimeEventType.RESPONSE_AUDIO_DELTA, self._handle_audio_delta)
        
        # Function calling
        self.register_processor(RealtimeEventType.RESPONSE_FUNCTION_CALL_ARGS_DONE, self._handle_function_call)
        self.register_processor(RealtimeEventType.RESPONSE_OUTPUT_ITEM_DONE, self._handle_output_item_done)
        
        # Conversation management
        self.register_processor(RealtimeEventType.CONVERSATION_ITEM_CREATED, self._handle_conversation_item)
        self.register_processor(RealtimeEventType.RESPONSE_DONE, self._handle_response_done)
        
        # Error handling
        self.register_processor(RealtimeEventType.ERROR, self._handle_error)
    
    async def _handle_session_created(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle session.created event."""
        logger.info(f"GPT-4o session created for {session.session_id}")
        
        # Extract session configuration from response
        session_data = event.data.get("session", {})
        if session_data:
            logger.debug(f"Session configuration: {session_data}")
        
        return event.data
    
    async def _handle_session_updated(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle session.updated event."""
        logger.debug(f"GPT-4o session updated for {session.session_id}")
        return event.data
    
    async def _handle_speech_started(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle input_audio_buffer.speech_started event."""
        logger.debug(f"Speech started in session {session.session_id}")
        # Could trigger interruption of TTS playback here
        return event.data
    
    async def _handle_speech_stopped(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle input_audio_buffer.speech_stopped event."""
        logger.debug(f"Speech stopped in session {session.session_id}")
        return event.data
    
    async def _handle_audio_delta(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle response.audio.delta event."""
        # Audio chunk received - could be processed here if needed
        return event.data
    
    async def _handle_function_call(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle response.function_call_arguments.done event."""
        if not self.function_registry:
            logger.warning("Function call received but no function registry available")
            return event.data
        
        try:
            # Extract function call details
            function_name = event.data.get("name")
            call_id = event.data.get("call_id")
            arguments_str = event.data.get("arguments", "{}")
            
            if not function_name or not call_id:
                logger.warning("Invalid function call event - missing name or call_id")
                return event.data
            
            # Parse arguments
            try:
                arguments = json.loads(arguments_str)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse function arguments: {e}")
                return event.data
            
            logger.info(f"Executing function {function_name} with call_id {call_id}")
            
            # Execute function (this should be async and non-blocking)
            # The function registry will handle sending the response back to GPT-4o
            if hasattr(self.function_registry, 'execute_function_async'):
                # Non-blocking execution
                import asyncio
                asyncio.create_task(self.function_registry.execute_function_async(
                    function_name, arguments, call_id, session
                ))
            else:
                # Fallback to synchronous execution
                result = await self.function_registry.execute_function(
                    function_name, arguments, call_id, session
                )
                logger.debug(f"Function {function_name} returned: {result}")
            
        except Exception as e:
            logger.error(f"Error handling function call: {e}")
        
        return event.data
    
    async def _handle_output_item_done(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle response.output_item.done event."""
        item = event.data.get("item", {})
        item_type = item.get("type")
        
        if item_type == "function_call":
            logger.debug(f"Function call item completed in session {session.session_id}")
        elif item_type == "message":
            logger.debug(f"Message item completed in session {session.session_id}")
        
        return event.data
    
    async def _handle_conversation_item(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle conversation.item.created event."""
        item = event.data.get("item", {})
        item_type = item.get("type")
        role = item.get("role")
        
        logger.debug(f"Conversation item created: type={item_type}, role={role}")
        
        # Track conversation items in session
        session.conversation_items.append(item)
        
        return event.data
    
    async def _handle_response_done(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle response.done event."""
        response = event.data.get("response", {})
        response_id = response.get("id")
        status = response.get("status")
        
        logger.info(f"Response completed: id={response_id}, status={status}")
        
        # Could trigger post-processing or analytics here
        return event.data
    
    async def _handle_error(self, event: RealtimeEvent, session: "RealtimeSession") -> Optional[Dict]:
        """Handle error events."""
        error = event.data.get("error", {})
        error_type = error.get("type")
        message = error.get("message")
        
        logger.error(f"GPT-4o API error in session {session.session_id}: {error_type} - {message}")
        
        # Could implement error recovery strategies here
        return event.data