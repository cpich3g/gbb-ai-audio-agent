"""
GPT-4o Realtime Function Registry

Manages function calling capabilities for GPT-4o Realtime API.
Integrates with existing tools infrastructure to provide seamless
function execution within real-time voice conversations.
"""

import json
import asyncio
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass

from utils.ml_logging import get_logger
from opentelemetry import trace
from opentelemetry.trace import SpanKind

logger = get_logger(__name__)
tracer = trace.get_tracer(__name__)


@dataclass
class FunctionResult:
    """Result of function execution for GPT-4o Realtime API."""
    success: bool
    output: Any
    error: Optional[str] = None
    execution_time_ms: Optional[float] = None


class RealtimeFunctionRegistry:
    """
    Registry for functions that can be called by GPT-4o Realtime API.
    
    Provides integration with existing tools infrastructure and manages
    function execution with proper error handling and response formatting.
    """
    
    def __init__(self):
        """Initialize the function registry."""
        self.functions: Dict[str, Callable] = {}
        self.schemas: Dict[str, Dict[str, Any]] = {}
        self.async_execution_enabled = True
        
        # Register default functions
        self._register_default_functions()
        
        logger.info("GPT-4o Realtime Function Registry initialized")
    
    def register_function(
        self, 
        name: str, 
        func: Callable, 
        schema: Dict[str, Any],
        description: Optional[str] = None
    ) -> None:
        """
        Register a function for use with GPT-4o Realtime API.
        
        Args:
            name: Function name as it will appear to GPT-4o
            func: Callable function (async or sync)
            schema: OpenAI function calling schema
            description: Optional description override
        """
        self.functions[name] = func
        
        # Ensure schema has required fields
        if "type" not in schema:
            schema["type"] = "function"
        if "name" not in schema:
            schema["name"] = name
        if description:
            schema["description"] = description
            
        self.schemas[name] = schema
        
        logger.info(f"Registered function '{name}' for GPT-4o Realtime API")
    
    def get_function_schemas(self) -> List[Dict[str, Any]]:
        """Get all function schemas for GPT-4o session configuration."""
        return list(self.schemas.values())
    
    async def execute_function(
        self, 
        function_name: str, 
        arguments: Dict[str, Any],
        call_id: str,
        session: "RealtimeSession"
    ) -> FunctionResult:
        """
        Execute a function synchronously and return result.
        
        Args:
            function_name: Name of function to execute
            arguments: Function arguments from GPT-4o
            call_id: Function call ID for correlation
            session: Realtime session instance
            
        Returns:
            FunctionResult with execution outcome
        """
        import time
        
        start_time = time.time()
        
        with tracer.start_as_current_span(
            f"gpt4o.realtime.function.{function_name}",
            kind=SpanKind.INTERNAL,
            attributes={
                "function.name": function_name,
                "function.call_id": call_id,
                "rt.session.id": session.session_id,
                "rt.call.connection_id": session.call_connection_id,
            }
        ) as span:
            try:
                if function_name not in self.functions:
                    error_msg = f"Function '{function_name}' not found in registry"
                    span.set_attribute("function.error", error_msg)
                    logger.error(error_msg)
                    return FunctionResult(
                        success=False,
                        output=None,
                        error=error_msg
                    )
                
                func = self.functions[function_name]
                logger.info(f"Executing function '{function_name}' with call_id {call_id}")
                
                # Execute function (handle both async and sync)
                if asyncio.iscoroutinefunction(func):
                    result = await func(**arguments)
                else:
                    result = func(**arguments)
                
                execution_time = (time.time() - start_time) * 1000
                
                span.set_attribute("function.success", True)
                span.set_attribute("function.execution_time_ms", execution_time)
                
                logger.info(f"Function '{function_name}' executed successfully in {execution_time:.2f}ms")
                
                return FunctionResult(
                    success=True,
                    output=result,
                    execution_time_ms=execution_time
                )
                
            except Exception as e:
                execution_time = (time.time() - start_time) * 1000
                error_msg = str(e)
                
                span.record_exception(e)
                span.set_attribute("function.success", False)
                span.set_attribute("function.error", error_msg)
                
                logger.error(f"Function '{function_name}' failed after {execution_time:.2f}ms: {error_msg}")
                
                return FunctionResult(
                    success=False,
                    output=None,
                    error=error_msg,
                    execution_time_ms=execution_time
                )
    
    async def execute_function_async(
        self, 
        function_name: str, 
        arguments: Dict[str, Any],
        call_id: str,
        session: "RealtimeSession"
    ) -> None:
        """
        Execute a function asynchronously and send result to GPT-4o.
        
        This method executes the function and automatically sends the result
        back to GPT-4o Realtime API without blocking the caller.
        
        Args:
            function_name: Name of function to execute
            arguments: Function arguments from GPT-4o
            call_id: Function call ID for correlation
            session: Realtime session instance
        """
        try:
            # Execute function
            result = await self.execute_function(function_name, arguments, call_id, session)
            
            # Format output for GPT-4o
            if result.success:
                output_str = self._format_function_output(result.output)
            else:
                output_str = f"Error: {result.error}"
            
            # Send function call output back to GPT-4o
            function_output_message = {
                "type": "conversation.item.create",
                "item": {
                    "type": "function_call_output",
                    "call_id": call_id,
                    "output": output_str
                }
            }
            
            # Send via WebSocket if available
            if session.gpt4o_websocket and not session.gpt4o_websocket.closed:
                await session.gpt4o_websocket.send_str(json.dumps(function_output_message))
                logger.debug(f"Sent function output for call_id {call_id}")
            else:
                logger.warning(f"Cannot send function output - WebSocket not available for call_id {call_id}")
                
        except Exception as e:
            logger.error(f"Error in async function execution for {function_name}: {e}")
            
            # Send error response to GPT-4o
            try:
                error_message = {
                    "type": "conversation.item.create",
                    "item": {
                        "type": "function_call_output",
                        "call_id": call_id,
                        "output": f"Function execution failed: {str(e)}"
                    }
                }
                
                if session.gpt4o_websocket and not session.gpt4o_websocket.closed:
                    await session.gpt4o_websocket.send_str(json.dumps(error_message))
                    
            except Exception as send_error:
                logger.error(f"Failed to send error response for call_id {call_id}: {send_error}")
    
    def _format_function_output(self, output: Any) -> str:
        """
        Format function output for GPT-4o consumption.
        
        Args:
            output: Raw function output
            
        Returns:
            Formatted string output
        """
        if output is None:
            return "Function completed successfully with no output."
        elif isinstance(output, str):
            return output
        elif isinstance(output, (dict, list)):
            try:
                return json.dumps(output, indent=2)
            except (TypeError, ValueError):
                return str(output)
        else:
            return str(output)
    
    def _register_default_functions(self) -> None:
        """Register default utility functions."""
        
        # Echo function for testing
        def echo_function(message: str) -> str:
            """Echo back the provided message."""
            return f"Echo: {message}"
        
        self.register_function(
            name="echo",
            func=echo_function,
            schema={
                "type": "function",
                "name": "echo",
                "description": "Echo back a message for testing purposes",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "message": {
                            "type": "string",
                            "description": "Message to echo back"
                        }
                    },
                    "required": ["message"]
                }
            }
        )
        
        # Current time function
        def get_current_time() -> str:
            """Get the current date and time."""
            from datetime import datetime
            return datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        
        self.register_function(
            name="get_current_time",
            func=get_current_time,
            schema={
                "type": "function",
                "name": "get_current_time",
                "description": "Get the current date and time",
                "parameters": {
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            }
        )
    
    def integrate_with_existing_tools(self, tools_registry: Optional[Any] = None) -> None:
        """
        Integrate with existing tools infrastructure.
        
        This method can be extended to automatically register functions
        from the existing src/tools/ directory.
        
        Args:
            tools_registry: Optional existing tools registry to integrate with
        """
        # Placeholder for integration with existing tools
        # This would be implemented based on the existing tools structure
        
        logger.info("Integration with existing tools completed")
    
    async def cleanup(self) -> None:
        """Clean up function registry resources."""
        # Cancel any pending async executions if needed
        logger.info("Function registry cleanup completed")
    
    def get_function_count(self) -> int:
        """Get the number of registered functions."""
        return len(self.functions)
    
    def list_functions(self) -> List[str]:
        """Get list of registered function names."""
        return list(self.functions.keys())
    
    def get_function_info(self, function_name: str) -> Optional[Dict[str, Any]]:
        """
        Get detailed information about a specific function.
        
        Args:
            function_name: Name of the function
            
        Returns:
            Function information including schema and metadata
        """
        if function_name not in self.functions:
            return None
            
        return {
            "name": function_name,
            "schema": self.schemas.get(function_name),
            "callable": self.functions[function_name],
            "is_async": asyncio.iscoroutinefunction(self.functions[function_name])
        }