# Agent - AI Agent with MCP Tool Integration

## What We Built

This is a LangGraph-based AI agent that:
- Connects to the MCP server to discover and use tools
- Uses Google's Gemini AI model for reasoning
- Streams responses in real-time
- Maintains conversation history per thread

## Configuration Changes

### 1. Gemini API Key Integration
**File**: `template_agent/src/core/agent.py`

Explicitly passed the Gemini API key to the model:
```python
model = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0.3,
    google_api_key=os.getenv("GEMINI_API_KEY"),
)
```

### 2. MCP Transport Protocol
**File**: `.env`

Set the correct transport protocol to match the MCP server:
```bash
MCP_TRANSPORT_PROTOCOL=streamable_http
```

### 3. Agent Host Configuration
**File**: `.env`

Used IPv4 address for better compatibility:
```bash
AGENT_HOST=http://127.0.0.1:8081
```

## Environment Configuration

### Required `.env` file
Create/update `template-agent/.env`:

```bash
# Gemini AI API Key (REQUIRED)
GEMINI_API_KEY="your-gemini-api-key-here"

# MCP Server Configuration
MCP_SERVER_NAME=template-mcp-server
MCP_SERVER_HOST=http://localhost:5001/mcp/
MCP_TRANSPORT_PROTOCOL=streamable_http

# Agent Configuration
AGENT_HOST=http://127.0.0.1:8081
AGENT_PORT=8081

# Optional: Langfuse for observability (not required)
# LANGFUSE_PUBLIC_KEY="pk-lf-..."
# LANGFUSE_SECRET_KEY="sk-lf-..."
# LANGFUSE_HOST="https://cloud.langfuse.com"
# LANGFUSE_TRACING_ENVIRONMENT="development"
```

### Get a Gemini API Key
1. Go to https://ai.google.dev/
2. Click "Get API key"
3. Create a new API key
4. Copy it to your `.env` file

**Note**: Free tier has a limit of 250 requests/day

## How to Run

### Prerequisites
- Python 3.11+
- MCP server running on port 5001
- Gemini API key configured in `.env`

### Installation
```bash
cd template-agent
pip install -e .
```

### Start the Agent
```bash
python -m template_agent.src.main
```

The agent will start on:
- **HTTP**: `http://127.0.0.1:8081`
- **Stream Endpoint**: `http://127.0.0.1:8081/v1/stream`

### Verify It's Running
```bash
curl http://127.0.0.1:8081/
# Should return: {"detail":"Not Found"} (this is expected - the root endpoint isn't used)

# Check the health endpoint
curl http://127.0.0.1:8081/health
```

### Test with a Question
```bash
curl -X POST http://127.0.0.1:8081/v1/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What are the stats for facebook/react?",
    "thread_id": "test-123",
    "user_id": "test-user",
    "stream_tokens": true
  }'
```

## How It Works

1. **Agent receives a question** from the UI or API call
2. **Connects to MCP server** to discover available tools
3. **Gemini model reasons** about which tool(s) to use
4. **Executes tools** through the MCP protocol
5. **Streams response** back to the client in real-time

## Available Endpoints

- `POST /v1/stream` - Stream agent responses
- `GET /v1/history/{thread_id}` - Get conversation history
- `POST /v1/feedback` - Submit feedback (Langfuse integration)

## Logs

Logs are written to `agent.log` in the template-agent directory.

To monitor in real-time:
```bash
tail -f agent.log
```

