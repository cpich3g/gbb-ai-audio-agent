# GPT-4o Realtime API Integration Study

> **Documentation Source**: [Microsoft Learn - GPT Realtime API via WebSockets](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/how-to/realtime-audio-websockets?tabs=preview)  
> **Reference**: [Realtime Audio Events Reference](https://learn.microsoft.com/en-us/azure/ai-foundry/openai/realtime-audio-reference)  
> **Study Date**: September 22, 2025  
> **Target**: Integration with gbb-ai-audio-agent workspace

---

## 📚 Executive Summary

This study analyzes Microsoft's official GPT-4o Realtime API documentation and presents a **modular integration strategy** for adding real-time voice capabilities to the existing gbb-ai-audio-agent workspace without breaking current functionality.

**Key Integration Opportunities:**
- **WebSocket-based Real-time Audio Streaming** with GPT-4o models
- **Voice Activity Detection (VAD)** with semantic understanding
- **Function Calling** integration with existing Azure services
- **Bidirectional Audio Processing** with streaming transcription
- **Modular Architecture** that complements existing ACS and Speech services

---

## 🚀 Core GPT-4o Realtime Capabilities

### Supported Models (as of 2025-04-01-preview)
```
• gpt-4o-mini-realtime-preview (2024-12-17)
• gpt-4o-realtime-preview (2024-12-17) 
• gpt-realtime (version 2025-08-28)
```

### Key Features
- **"Speech in, Speech out"** conversational interactions
- **Low-latency streaming** via WebSockets
- **Server-side VAD** (Voice Activity Detection)
- **Function calling** with real-time execution
- **Simultaneous audio/text** processing
- **Conversation context** management

---

## 🔌 WebSocket Connection Architecture

### Connection Endpoint
```
wss://<azure-openai-endpoint>.openai.azure.com/openai/realtime?api-version=2025-04-01-preview&deployment=<deployment-name>
```

### Authentication Options
```python
# 1. Managed Identity (Recommended for Production)
headers = {
    "Authorization": f"Bearer {azure_token}"
}

# 2. API Key (Development)
params = {
    "api-key": "<api-key>",
    "api-version": "2025-04-01-preview", 
    "deployment": "<deployment-name>"
}
```

### Session Lifecycle
```
1. WebSocket Connection → session.created event
2. Session Configuration → session.update event  
3. Conversation Management → multiple conversations supported
4. Real-time Audio Streaming → bidirectional audio flow
5. Response Generation → automatic or manual triggers
```

---

## 🎭 Event-Driven Message System

### Client Events (9 types)
```python
# Session Management
session.update                          # Configure session parameters

# Audio Buffer Management  
input_audio_buffer.append              # Stream audio to server
input_audio_buffer.commit              # Commit audio for processing
input_audio_buffer.clear               # Clear buffered audio

# Conversation Management
conversation.item.create               # Add conversation items
conversation.item.delete               # Remove conversation items
conversation.item.truncate             # Truncate assistant audio

# Response Control
response.create                        # Trigger model response
response.cancel                        # Cancel in-progress response
```

### Server Events (28 types)
```python
# Session Events
session.created                        # Session initialization
session.updated                        # Session configuration update

# Audio Processing Events
response.audio.delta                   # Streaming audio chunks
response.audio.done                    # Audio generation complete
input_audio_buffer.speech_started      # VAD detected speech
input_audio_buffer.speech_stopped      # VAD detected silence

# Conversation Events  
conversation.item.created              # New conversation item
response.done                          # Complete response generated

# Function Calling Events
response.function_call_arguments.delta # Streaming function args
response.function_call_arguments.done  # Function call complete

# Transcription Events
response.audio_transcript.delta        # Streaming audio transcription
conversation.item.input_audio_transcription.completed
```

---

## 🛠️ Proposed Integration Architecture

### 1. Modular WebSocket Service
```python
# src/realtime/websocket_manager.py
class GPT4oRealtimeManager:
    """
    Manages GPT-4o Realtime API WebSocket connections.
    Integrates with existing FastAPI app without disrupting current services.
    """
    
    def __init__(self, azure_openai_endpoint: str, deployment: str):
        self.endpoint = azure_openai_endpoint
        self.deployment = deployment
        self.active_sessions = {}  # Track active connections
        
    async def create_session(self, call_connection_id: str) -> "RealtimeSession":
        """Create new real-time session with correlation ID"""
        
    async def handle_websocket_connection(self, websocket: WebSocket):
        """Handle incoming WebSocket connections from frontend"""
        
    async def forward_audio_stream(self, session_id: str, audio_data: bytes):
        """Forward audio to GPT-4o Realtime API"""
        
    async def process_server_events(self, session_id: str):
        """Process events from GPT-4o API and route to appropriate handlers"""
```

### 2. Integration with Existing Pools
```python
# Leverage existing infrastructure
from src.pools.connection_manager import ThreadSafeConnectionManager
from src.pools.session_manager import ThreadSafeSessionManager

class RealtimeSessionManager:
    """
    Extends existing session management to include GPT-4o Realtime sessions.
    Maintains compatibility with current ACS call management.
    """
    
    def __init__(self, 
                 conn_manager: ThreadSafeConnectionManager,
                 session_manager: ThreadSafeSessionManager):
        self.conn_manager = conn_manager
        self.session_manager = session_manager
        self.realtime_sessions = {}
        
    async def create_realtime_session(self, call_connection_id: str):
        """Create GPT-4o session linked to existing call session"""
        
    async def sync_with_acs_session(self, call_connection_id: str):
        """Synchronize realtime session with ACS call state"""
```

### 3. Function Calling Integration
```python
# src/realtime/function_registry.py
class RealtimeFunctionRegistry:
    """
    Registers existing tools/functions for use with GPT-4o Realtime API.
    Leverages existing src/tools/ infrastructure.
    """
    
    def __init__(self):
        self.functions = {}
        self._register_existing_tools()
        
    def _register_existing_tools(self):
        """Register existing tools from src/tools/ for real-time use"""
        # Integrate with existing Azure Search, Cosmos DB, etc.
        
    async def execute_function(self, function_name: str, arguments: dict):
        """Execute function call with existing tool infrastructure"""
        
    def get_function_schema(self) -> List[Dict]:
        """Return OpenAI function calling schema for registered tools"""
```

### 4. Audio Processing Pipeline
```python
# src/realtime/audio_processor.py
class RealtimeAudioProcessor:
    """
    Processes audio streams for GPT-4o Realtime API.
    Integrates with existing Speech services for hybrid processing.
    """
    
    def __init__(self, speech_pool: AsyncPool):
        self.speech_pool = speech_pool  # Reuse existing TTS/STT pools
        
    async def process_input_audio(self, audio_bytes: bytes) -> bytes:
        """Process incoming audio before sending to GPT-4o"""
        # Optional: Use existing VAD or audio preprocessing
        
    async def process_output_audio(self, audio_delta: str) -> bytes:
        """Process audio response from GPT-4o"""
        # Decode base64, apply any post-processing
        
    async def fallback_to_existing_services(self, audio_bytes: bytes):
        """Fallback to existing Speech services if needed"""
        # Maintain compatibility with current STT/TTS pools
```

---

## 🔧 Implementation Strategy

### Phase 1: Core WebSocket Infrastructure
```python
# apps/rtagent/backend/src/services/realtime/
├── __init__.py
├── websocket_manager.py      # Core WebSocket management
├── session_manager.py        # Session lifecycle
├── event_handlers.py         # Event processing
└── audio_processor.py        # Audio stream handling
```

### Phase 2: API Route Integration
```python
# apps/rtagent/backend/api/v1/realtime/
├── __init__.py
├── router.py                 # FastAPI WebSocket routes
├── schemas.py                # Pydantic models for events
└── endpoints.py              # WebSocket endpoint handlers

# New route: /api/v1/realtime/websocket
@router.websocket("/websocket")
async def realtime_websocket_endpoint(
    websocket: WebSocket,
    call_connection_id: str = Query(...),
    deployment: str = Query("gpt-4o-realtime-preview")
):
    """
    WebSocket endpoint for GPT-4o Realtime API integration.
    Maintains compatibility with existing authentication middleware.
    """
```

### Phase 3: Frontend Integration
```typescript
// Frontend WebSocket client for GPT-4o Realtime
class GPT4oRealtimeClient {
    private wsConnection: WebSocket;
    private audioContext: AudioContext;
    
    constructor(endpoint: string, callConnectionId: string) {
        this.wsConnection = new WebSocket(
            `${endpoint}/api/v1/realtime/websocket?call_connection_id=${callConnectionId}`
        );
    }
    
    async startAudioStream(): Promise<void> {
        // Capture microphone audio and stream to backend
    }
    
    async playAudioResponse(audioData: string): Promise<void> {
        // Play base64 audio from GPT-4o response
    }
}
```

---

## 📊 Configuration Integration

### Environment Variables
```bash
# Add to existing .env configuration
AZURE_OPENAI_REALTIME_ENDPOINT=https://<service>.openai.azure.com
AZURE_OPENAI_REALTIME_DEPLOYMENT=gpt-4o-realtime-preview
AZURE_OPENAI_REALTIME_API_VERSION=2025-04-01-preview
AZURE_OPENAI_REALTIME_VOICE=alloy  # alloy, echo, shimmer

# Session Configuration
REALTIME_TEMPERATURE=0.8
REALTIME_MAX_TOKENS=inf
REALTIME_VAD_THRESHOLD=0.5
REALTIME_VAD_SILENCE_DURATION=300
REALTIME_ENABLE_TRANSCRIPTION=true
```

### App Configuration Integration
```python
# config/app_settings.py - Extend existing configuration
@dataclass
class RealtimeConfig:
    endpoint: str = os.getenv("AZURE_OPENAI_REALTIME_ENDPOINT")
    deployment: str = os.getenv("AZURE_OPENAI_REALTIME_DEPLOYMENT", "gpt-4o-realtime-preview")
    api_version: str = os.getenv("AZURE_OPENAI_REALTIME_API_VERSION", "2025-04-01-preview")
    voice: str = os.getenv("AZURE_OPENAI_REALTIME_VOICE", "alloy")
    temperature: float = float(os.getenv("REALTIME_TEMPERATURE", "0.8"))
    max_tokens: Union[int, str] = os.getenv("REALTIME_MAX_TOKENS", "inf")
    enable_vad: bool = os.getenv("REALTIME_ENABLE_VAD", "true").lower() == "true"
    vad_threshold: float = float(os.getenv("REALTIME_VAD_THRESHOLD", "0.5"))
    enable_transcription: bool = os.getenv("REALTIME_ENABLE_TRANSCRIPTION", "true").lower() == "true"

# Integrate with existing AppConfig
@dataclass  
class AppConfig:
    # ... existing config ...
    realtime: RealtimeConfig = field(default_factory=RealtimeConfig)
```

---

## 🎪 Event Message Examples

### Session Configuration
```json
{
  "type": "session.update",
  "session": {
    "modalities": ["text", "audio"],
    "instructions": "You are a helpful voice assistant integrated with Azure services. Keep responses concise for voice interaction.",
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
    "tools": [
      {
        "type": "function",
        "name": "search_knowledge_base",
        "description": "Search the customer knowledge base",
        "parameters": {
          "type": "object",
          "properties": {
            "query": {"type": "string", "description": "Search query"}
          },
          "required": ["query"]
        }
      }
    ],
    "tool_choice": "auto"
  }
}
```

### Audio Streaming
```json
// Input audio
{
  "type": "input_audio_buffer.append",
  "audio": "base64-encoded-pcm16-audio-data"
}

// Output audio response
{
  "type": "response.audio.delta", 
  "response_id": "resp_123",
  "item_id": "item_456",
  "output_index": 0,
  "content_index": 0,
  "delta": "base64-encoded-audio-chunk"
}
```

### Function Calling
```json
// Function call from model
{
  "type": "response.function_call_arguments.done",
  "response_id": "resp_123",
  "item_id": "item_456", 
  "call_id": "call_789",
  "arguments": "{\"query\": \"customer billing information\"}"
}

// Function result back to model
{
  "type": "conversation.item.create",
  "item": {
    "type": "function_call_output",
    "call_id": "call_789",
    "output": "Customer billing shows last payment on 2024-01-15 for $89.99"
  }
}
```

---

## 🚦 Integration Points with Existing Architecture

### 1. ACS Integration
```python
# Coordinate GPT-4o Realtime with existing ACS calls
class HybridCallManager:
    """
    Manages calls that use both ACS and GPT-4o Realtime API.
    Allows seamless switching between traditional and AI-powered interactions.
    """
    
    async def initiate_realtime_session(self, call_connection_id: str):
        """Start GPT-4o session for existing ACS call"""
        
    async def transfer_to_acs_agent(self, call_connection_id: str):
        """Transfer from AI to human agent via existing ACS infrastructure"""
        
    async def enable_realtime_assist(self, call_connection_id: str):
        """Enable AI assistance for human agents"""
```

### 2. Speech Service Coordination
```python
# Use GPT-4o Realtime alongside existing Speech services
class HybridSpeechManager:
    """
    Coordinates between GPT-4o Realtime and existing Azure Speech services.
    Provides fallback and specialized processing capabilities.
    """
    
    async def choose_processing_mode(self, audio_context: dict) -> str:
        """Decide between GPT-4o Realtime vs traditional Speech services"""
        # Based on call type, language, complexity, etc.
        
    async def parallel_processing(self, audio_bytes: bytes):
        """Process audio with both GPT-4o and traditional services for comparison"""
```

### 3. Memory Integration
```python
# Integrate with existing agenticmemory and stateful services
class RealtimeMemoryManager:
    """
    Manages conversation memory for GPT-4o Realtime sessions.
    Integrates with existing memory infrastructure.
    """
    
    async def store_realtime_conversation(self, session_id: str, conversation: dict):
        """Store conversation in existing memory systems"""
        
    async def retrieve_context(self, session_id: str) -> dict:
        """Retrieve conversation context from existing memory"""
        
    async def sync_with_cosmos(self, session_id: str):
        """Synchronize with existing Cosmos DB storage"""
```

---

## 🔐 Security & Authentication

### Entra ID Integration
```python
# Extend existing authentication middleware
@app.middleware("http")
async def realtime_auth_middleware(request: Request, call_next):
    """
    Extends existing Entra ID authentication for GPT-4o Realtime endpoints.
    Maintains consistent security posture across all services.
    """
    path = request.url.path
    
    # Apply existing authentication logic
    if path.startswith("/api/v1/realtime"):
        # Additional validation for real-time endpoints
        await validate_realtime_permissions(request)
        
    return await call_next(request)
```

### Token Management
```python
# Integrate with existing Azure auth utilities
from utils.azure_auth import get_credential, get_bearer_token_provider

class RealtimeAuthManager:
    """
    Manages authentication tokens for GPT-4o Realtime API.
    Reuses existing credential management infrastructure.
    """
    
    def __init__(self):
        self.credential = get_credential()
        self.token_provider = get_bearer_token_provider(
            self.credential, 
            "https://cognitiveservices.azure.com/.default"
        )
        
    async def get_realtime_token(self) -> str:
        """Get fresh token for GPT-4o Realtime API access"""
        return self.token_provider()
```

---

## 📈 Monitoring & Telemetry

### OpenTelemetry Integration
```python
# Extend existing telemetry infrastructure
class RealtimeTelemetry:
    """
    Provides comprehensive telemetry for GPT-4o Realtime operations.
    Integrates with existing OpenTelemetry infrastructure.
    """
    
    def __init__(self, tracer: Tracer):
        self.tracer = tracer
        
    @contextmanager
    def trace_realtime_session(self, session_id: str, call_connection_id: str):
        """Create spans for real-time session operations"""
        with self.tracer.start_as_current_span(
            "gpt4o.realtime.session",
            kind=SpanKind.SERVER,
            attributes={
                "rt.session.id": session_id,
                "rt.call.connection_id": call_connection_id,
                "service.name": "gpt4o-realtime",
            }
        ) as span:
            yield span
            
    def record_audio_metrics(self, audio_duration_ms: int, processing_time_ms: int):
        """Record audio processing metrics"""
        
    def record_function_call_metrics(self, function_name: str, execution_time_ms: int):
        """Record function calling performance metrics"""
```

### Health Monitoring
```python
# Extend existing health check infrastructure
from apps.rtagent.backend.api.v1.health.router import health_router

@health_router.get("/realtime")
async def realtime_health_check():
    """
    Health check endpoint for GPT-4o Realtime services.
    Validates connectivity and service availability.
    """
    return {
        "status": "healthy",
        "realtime_endpoint": "connected",
        "active_sessions": len(realtime_manager.active_sessions),
        "deployment": "gpt-4o-realtime-preview"
    }
```

---

## 🚀 Deployment Considerations

### Container Updates
```dockerfile
# Extend existing Dockerfile
# No changes needed - GPT-4o Realtime uses WebSockets over HTTPS
# Existing container configuration supports WebSocket connections
```

### Environment Configuration
```yaml
# azure.yaml - Add realtime configuration
realtime:
  enabled: true
  deployment: gpt-4o-realtime-preview
  voice: alloy
  enable_vad: true
  enable_transcription: true
```

### Infrastructure as Code
```bicep
// infra/bicep/ - Add realtime-specific resources if needed
// Most resources can reuse existing Azure OpenAI deployment
// May need additional deployment for realtime models

param realtimeDeploymentName string = 'gpt-4o-realtime'
param realtimeModelName string = 'gpt-4o-realtime-preview'

resource realtimeDeployment 'Microsoft.CognitiveServices/accounts/deployments@2023-05-01' = {
  name: realtimeDeploymentName
  parent: openAiAccount
  properties: {
    model: {
      format: 'OpenAI'
      name: realtimeModelName
      version: '2024-12-17'
    }
    raiPolicyName: 'Microsoft.Default'
  }
}
```

---

## 🎯 Recommended Implementation Roadmap

### Week 1-2: Foundation Setup
1. **Create modular WebSocket infrastructure** in `src/realtime/`
2. **Extend configuration system** to include GPT-4o Realtime settings
3. **Add basic WebSocket endpoint** to existing FastAPI router
4. **Implement authentication integration** with existing Entra ID middleware

### Week 3-4: Core Functionality  
1. **Implement event handling system** for GPT-4o Realtime messages
2. **Create audio processing pipeline** with existing Speech service integration
3. **Add function calling registry** leveraging existing tools infrastructure
4. **Develop session management** coordinated with existing ACS sessions

### Week 5-6: Advanced Features
1. **Build hybrid call management** (ACS + GPT-4o coordination)
2. **Integrate memory systems** with existing agenticmemory infrastructure
3. **Add comprehensive telemetry** extending existing OpenTelemetry setup
4. **Create frontend WebSocket client** for real-time audio interaction

### Week 7-8: Testing & Optimization
1. **End-to-end testing** with existing call flows
2. **Performance optimization** and latency reduction
3. **Security validation** and penetration testing
4. **Documentation and deployment guides**

---

## ⚠️ Risk Mitigation Strategies

### Backward Compatibility
- **Feature flags** to enable/disable GPT-4o Realtime functionality
- **Graceful fallback** to existing Speech services if realtime fails
- **Independent deployment** - realtime features don't affect existing functionality
- **Incremental rollout** - test with subset of calls before full deployment

### Performance Considerations
- **Connection pooling** for WebSocket management
- **Resource monitoring** to prevent memory leaks in long-running sessions
- **Rate limiting** to manage API usage and costs
- **Circuit breaker pattern** for external service dependencies

### Cost Management
- **Usage tracking** and budget alerts for GPT-4o Realtime API calls
- **Intelligent routing** - use realtime only when beneficial
- **Token optimization** - efficient prompt engineering for voice interactions
- **Caching strategies** for repeated function calls and responses

---

## 📋 Success Metrics

### Technical Metrics
- **WebSocket connection stability** (>99% uptime)
- **Audio latency** (<300ms end-to-end)
- **Function calling accuracy** (>95% successful executions)
- **Integration compatibility** (no impact on existing call flows)

### Business Metrics
- **Voice interaction quality** (user satisfaction scores)
- **Resolution efficiency** (reduced call handling time)
- **Agent productivity** (enhanced assistance capabilities)
- **Customer experience** (improved self-service rates)

---

## 🎯 Conclusion

The GPT-4o Realtime API integration provides a **powerful enhancement** to the existing gbb-ai-audio-agent workspace, enabling:

- **Natural voice conversations** with AI assistance
- **Real-time function calling** leveraging existing Azure services
- **Seamless integration** with current ACS and Speech infrastructure
- **Modular architecture** that preserves existing functionality

The proposed implementation strategy ensures **minimal risk** while **maximizing value** through careful integration with existing systems and comprehensive fallback mechanisms.

This integration positions the gbb-ai-audio-agent as a **cutting-edge voice AI platform** while maintaining the robust, production-ready architecture already established.