# Azure Samples VoiceRAG Backend Study

> **Repository**: [Azure-Samples/aisearch-openai-rag-audio](https://github.com/Azure-Samples/aisearch-openai-rag-audio)  
> **Focus**: Backend Architecture Analysis (app/backend directory)  
> **Study Date**: September 22, 2025

## 📚 Overview

VoiceRAG is a production-grade application pattern that demonstrates **Real-Time Voice + RAG** using:
- **Azure OpenAI GPT-4o Realtime API** for audio processing
- **Azure AI Search** for knowledge base retrieval
- **FastAPI/aiohttp** backend with WebSocket communication
- **React TypeScript** frontend with real-time audio handling

---

## 🏗️ Backend Architecture

### Core Components

#### 1. **RTMiddleTier Class** (`rtmt.py`)
The heart of the backend - a WebSocket proxy that sits between client and Azure OpenAI Realtime API.

**Key Responsibilities:**
```python
class RTMiddleTier:
    # WebSocket proxy between client ↔ Azure OpenAI Realtime API
    # Tool execution (RAG search, grounding reports)
    # Message filtering & transformation
    # Session management & configuration enforcement
```

**Message Flow:**
```
Client → RTMiddleTier → Azure OpenAI Realtime API
   ↑                           ↓
   ← Message Transform ←────────┘
```

**Critical Methods:**
- `_process_message_to_server()`: Injects system message, tools, temperature
- `_process_message_to_client()`: Filters/transforms responses, handles tool calls
- `_forward_messages()`: Bidirectional WebSocket proxy with concurrent message handling

#### 2. **RAG Tools Integration** (`ragtools.py`)
Implements function calling for Azure AI Search integration.

**Tool Schema:**
```python
_search_tool_schema = {
    "type": "function",
    "name": "search",
    "description": "Search the knowledge base...",
    "parameters": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query"}
        }
    }
}
```

**Search Implementation:**
- **Hybrid Search**: Text + Vector queries combined
- **Semantic Ranker**: Uses Azure AI Search semantic configuration
- **Vector Queries**: Embeddings-based similarity search with k=50
- **Result Formatting**: `[source_id]: content\n-----\n` format

#### 3. **Application Factory** (`app.py`)
FastAPI/aiohttp application setup with dependency injection.

**Authentication Strategy:**
```python
# Credential resolution priority:
# 1. API Keys (if provided)
# 2. AzureDeveloperCliCredential (local dev)
# 3. DefaultAzureCredential (production)
```

---

## 🔄 Real-Time Message Processing

### Client → Server Flow
```python
async def _process_message_to_server(self, msg, ws):
    # 1. Parse incoming message
    message = json.loads(msg.data)
    
    # 2. Inject server-side configuration
    if message["type"] == "session.update":
        session["instructions"] = self.system_message
        session["tools"] = [tool.schema for tool in self.tools.values()]
        session["tool_choice"] = "auto" if len(self.tools) > 0 else "none"
    
    # 3. Forward to OpenAI
    return json.dumps(message)
```

### Server → Client Flow
```python
async def _process_message_to_client(self, msg, client_ws, server_ws):
    # 1. Handle tool execution
    if message["type"] == "response.output_item.done":
        if message["item"]["type"] == "function_call":
            # Execute tool (search, grounding)
            result = await tool.target(json.loads(args))
            # Send result back to OpenAI
            await server_ws.send_json({
                "type": "conversation.item.create",
                "item": {"type": "function_call_output", ...}
            })
    
    # 2. Filter sensitive information
    elif message["type"] == "session.created":
        # Hide instructions, tools from client
        session["instructions"] = ""
        session["tools"] = []
    
    return updated_message
```

---

## 🛠️ Tool System Architecture

### Tool Execution Pattern
```python
class Tool:
    target: Callable[..., ToolResult]  # Async function
    schema: dict                       # OpenAI function schema

class ToolResult:
    text: str
    destination: ToolResultDirection   # TO_SERVER | TO_CLIENT
```

### Search Tool Implementation
```python
async def _search_tool(search_client, ...args) -> ToolResult:
    # 1. Build hybrid query
    vector_queries = [VectorizableTextQuery(text=args['query'], k_nearest_neighbors=50)]
    
    # 2. Execute search
    results = await search_client.search(
        search_text=args["query"],
        query_type="semantic",
        vector_queries=vector_queries,
        top=5
    )
    
    # 3. Format results
    result = ""
    async for r in results:
        result += f"[{r[identifier_field]}]: {r[content_field]}\n-----\n"
    
    return ToolResult(result, ToolResultDirection.TO_SERVER)
```

---

## 🎯 System Prompt Strategy

**Optimized for Voice UX:**
```python
system_message = """
You are a helpful assistant. Only answer questions based on information 
you searched in the knowledge base, accessible with the 'search' tool. 

The user is listening to answers with audio, so it's *super* important 
that answers are as short as possible, a single sentence if at all possible. 

Never read file names or source names or keys out loud. 

Always use the following step-by-step instructions:
1. Always use the 'search' tool to check the knowledge base
2. Always use the 'report_grounding' tool to report sources  
3. Produce an answer that's as short as possible
""".strip()
```

---

## 🌐 WebSocket Connection Management

### Connection Flow
```python
async def _websocket_handler(self, request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    await self._forward_messages(ws)  # Main proxy loop
    return ws

async def _forward_messages(self, ws):
    # Establish connection to OpenAI Realtime API
    async with aiohttp.ClientSession() as session:
        async with session.ws_connect("/openai/realtime", headers=headers) as target_ws:
            # Concurrent bidirectional message forwarding
            await asyncio.gather(
                from_client_to_server(),
                from_server_to_client()
            )
```

### Authentication Headers
```python
# API Key or Bearer Token
headers = {"api-key": self.key} if self.key else {"Authorization": f"Bearer {token}"}
params = {"api-version": "2024-10-01-preview", "deployment": self.deployment}
```

---

## 📦 Deployment Architecture

### Container Structure
```dockerfile
# Multi-stage build
FROM node:20-slim AS build-stage
# Build Vite React frontend → /app/static

FROM python:3.12-slim AS production-stage  
# Copy backend + static files
# Install Python dependencies
# Run with Gunicorn + aiohttp worker
```

### Production Configuration
```python
# Gunicorn with async worker
CMD ["python3", "-m", "gunicorn", "app:create_app", 
     "-b", "0.0.0.0:8000", 
     "--worker-class", "aiohttp.GunicornWebWorker"]
```

---

## 🔧 Configuration Management

### Environment Variables
```bash
# Core OpenAI Configuration
AZURE_OPENAI_ENDPOINT=https://<service>.openai.azure.com
AZURE_OPENAI_REALTIME_DEPLOYMENT=gpt-4o-realtime-preview
AZURE_OPENAI_REALTIME_VOICE_CHOICE=alloy|echo|shimmer

# Search Configuration  
AZURE_SEARCH_ENDPOINT=https://<service>.search.windows.net
AZURE_SEARCH_INDEX=<index_name>
AZURE_SEARCH_SEMANTIC_CONFIGURATION=default
AZURE_SEARCH_IDENTIFIER_FIELD=chunk_id
AZURE_SEARCH_CONTENT_FIELD=chunk
AZURE_SEARCH_EMBEDDING_FIELD=text_vector
```

### Credential Resolution
```python
# Priority order:
1. AZURE_OPENAI_API_KEY / AZURE_SEARCH_API_KEY (explicit keys)
2. AzureDeveloperCliCredential (local development)  
3. DefaultAzureCredential (managed identity in production)
```

---

## 🎭 Frontend Integration Points

### WebSocket Communication
```typescript
// Frontend connects to backend proxy endpoint
const wsEndpoint = useDirectAoaiApi 
    ? `${aoaiEndpoint}/openai/realtime?api-key=${key}&deployment=${model}`
    : `/realtime`;  // Backend proxy route

// Message types handled:
- response.audio.delta        → Play audio chunks
- response.done              → End of response  
- input_audio_buffer.speech_started → Stop playback
- extension.middle_tier_tool_response → Show grounding files
```

### Audio Processing
```typescript
// 24kHz PCM audio format
const SAMPLE_RATE = 24000;

// Base64 encoded audio chunks
const addUserAudio = (base64Audio: string) => {
    sendJsonMessage({
        type: "input_audio_buffer.append",
        audio: base64Audio
    });
};
```

---

## 🚀 Key Design Patterns

### 1. **Middleware Pattern**
RTMiddleTier acts as transparent proxy with selective message transformation.

### 2. **Tool Function Calling**
OpenAI function calling seamlessly integrated with Azure AI Search.

### 3. **Async Concurrency**
Bidirectional WebSocket forwarding with `asyncio.gather()`.

### 4. **Configuration Injection**
Server-side control over model parameters, tools, and system messages.

### 5. **Credential Abstraction**
Unified credential handling for both development and production.

---

## 💡 Production Considerations

### Security
- **No API Keys in Frontend**: All Azure service access through backend
- **Managed Identity**: Production deployment uses Azure managed identity
- **Message Filtering**: Sensitive configuration hidden from client

### Performance  
- **Streaming Audio**: Real-time audio chunk processing
- **Concurrent Connections**: Async WebSocket handling
- **Connection Pooling**: aiohttp session management

### Observability
- **Structured Logging**: JSON logs with correlation IDs
- **Error Handling**: Graceful WebSocket disconnection handling
- **Health Checks**: Built-in endpoint monitoring

---

## 🎯 Integration Opportunities for Our Codebase

### Alignment with Our Architecture
1. **RTMiddleTier Pattern**: Similar to our ACS media streaming proxy
2. **Tool System**: Could integrate with our `tools/` module
3. **Async WebSocket Handling**: Matches our real-time requirements
4. **Azure Service Integration**: Consistent with our Azure-first approach

### Potential Adoptions
1. **System Prompt Strategy**: Voice-optimized prompting techniques
2. **Hybrid Search Implementation**: Vector + semantic search patterns  
3. **Configuration Injection**: Server-side parameter enforcement
4. **Error Handling Patterns**: Graceful connection management

---

## 📝 Summary

The Azure Samples VoiceRAG backend demonstrates a **production-ready real-time voice + RAG architecture** with:

- **Clean separation** between client and Azure services via middleware proxy
- **Sophisticated tool integration** with Azure AI Search
- **Voice-optimized** system prompting and response handling  
- **Production deployment** patterns with container orchestration
- **Security-first** credential and configuration management

This serves as an excellent reference for implementing similar real-time voice applications with RAG capabilities in our own codebase.