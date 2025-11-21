# Complete System Workflow

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                   USER'S BROWSER                                │
│              http://localhost:5173                              │
│          React Frontend (Vite Dev Server)                       │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 1. User types: "What are the stats for facebook/react?"
                       │    POST /api/v1/stream
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│              VITE DEV SERVER (localhost:5173)                   │
│                   Proxy Layer                                   │
│   Proxies /api/* → http://127.0.0.1:5003                       │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 2. Proxied to UI backend
                       │    POST http://127.0.0.1:5003/api/v1/stream
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│            UI BACKEND (localhost:5003)                          │
│              Fastify + Node.js                                  │
│   File: src/server/controllers/v1/agent.ts                     │
│   • Receives user message                                       │
│   • Sets up SSE headers (text/event-stream)                     │
│   • Hijacks response for manual streaming                       │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 3. Proxies to Agent
                       │    POST http://127.0.0.1:8081/v1/stream
                       │    Body: {message, thread_id, user_id, stream_tokens: true}
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│              AGENT (localhost:8081)                             │
│         LangGraph + Ollama/Gemini AI                            │
│   File: template_agent/src/core/agent.py                       │
│   • Receives streaming request                                  │
│   • Initializes AgentManager                                    │
│   • Connects to MCP server                                      │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 4. Discovers available tools
                       │    GET http://localhost:5001/mcp/
                       │    Response: list of 5 tools
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│           MCP SERVER (localhost:5001)                           │
│                  FastMCP Server                                 │
│   File: template_mcp_server/src/mcp.py                         │
│   • Exposes 5 tools via MCP protocol                            │
│   • Registers tool schemas and implementations                  │
└─────────────────────────────────────────────────────────────────┘
                       │
                       │ 5. Agent receives tool list:
                       │    - multiply_numbers
                       │    - get_code_review
                       │    - get_redhat_logo
                       │    - get_github_repo_stats ⭐
                       │    - get_github_dependencies ⭐
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│              OLLAMA / GEMINI AI MODEL                           │
│         Running locally (Ollama) or via API (Gemini)            │
│   • Receives user message + available tools                     │
│   • Reasons about which tool(s) to use                          │
│   • Generates tool call with parameters                         │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 6. AI decides to call tool
                       │    Tool: get_github_repo_stats
                       │    Args: {repository: "facebook/react"}
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│              AGENT TOOL EXECUTOR                                │
│         (Part of LangGraph agent loop)                          │
│   • Streams event: {"type":"message", tool_calls:[...]}         │
│   • Calls MCP server to execute tool                            │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 7. Execute tool via MCP
                       │    POST http://localhost:5001/mcp/
                       │    Call: get_github_repo_stats("facebook/react")
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│              MCP SERVER - TOOL EXECUTION                        │
│   File: src/tools/github_stats_tool.py                         │
│   • Validates input: "facebook/react"                           │
│   • Makes GitHub API call                                       │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 8. Call GitHub API
                       │    GET https://api.github.com/repos/facebook/react
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│                   GITHUB API                                    │
│         https://api.github.com/repos/                           │
│   • Returns repository data                                     │
│   • Stars, forks, issues, PRs, etc.                             │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 9. GitHub returns data:
                       │    {stars: 232000, forks: 47000, ...}
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│              MCP SERVER - FORMAT RESPONSE                       │
│   • Parses GitHub API response                                  │
│   • Formats as structured data                                  │
│   • Returns to Agent                                            │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 10. Tool result returned to Agent
                       │     {"status":"success", "stats":{...}}
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│              AGENT - PROCESS TOOL RESULT                        │
│   • Streams event: {"type":"message", "content": tool result}   │
│   • Sends tool result back to AI model                          │
│   • AI synthesizes final response                               │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 11. AI generates response
                       │     "Here are the stats for facebook/react..."
                       │     Streams token by token
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│              AGENT - STREAM RESPONSE                            │
│   • Streams each token as JSON event                            │
│   • {"type":"token","content":"Here"}                           │
│   • {"type":"token","content":" are"}                           │
│   • {"type":"token","content":" the"}                           │
│   • ... continues ...                                           │
│   • {"type":"message","content":"Here are the stats..."}        │
│   • [DONE]                                                      │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 12. Stream flows back through UI backend
                       │     Each chunk is written as received
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│            UI BACKEND - PROXY STREAM                            │
│   File: src/server/controllers/v1/agent.ts                     │
│   • reply.hijack() - takes control of response                  │
│   • agentResponse.body.on('data') - receives chunks             │
│   • reply.raw.write(chunk) - forwards to browser                │
└──────────────────────┬──────────────────────────────────────────┘
                       │
                       │ 13. Stream reaches browser
                       │     Frontend processes events
                       │
                       ↓
┌─────────────────────────────────────────────────────────────────┐
│           BROWSER - PROCESS STREAM                              │
│   File: src/frontend/hooks/useDataStream.tsx                   │
│   • response.body.getReader() - reads stream                    │
│   • Parses JSON events line by line                             │
│   • Updates UI state with each token                            │
│   • Renders response in real-time                               │
└─────────────────────────────────────────────────────────────────┘
                       │
                       │ 14. User sees response appear
                       │     Token by token, in real-time
                       │
                       ↓
                  ✅ COMPLETE!
```

## Detailed Step-by-Step Workflow

### Phase 1: User Input → UI Backend

**Step 1-3:** User types question in browser
- Frontend sends POST to `/api/v1/stream`
- Vite proxy forwards to UI backend (port 5003)
- UI backend prepares to proxy to agent

**Key Code:**
```typescript
// template-ui/src/server/controllers/v1/agent.ts
export async function handleStreamPost(...) {
  reply.hijack(); // Take manual control
  
  // Proxy to agent
  const agentResponse = await fetch(`${agentHost}/v1/stream`, {
    method: 'POST',
    body: JSON.stringify({message, thread_id, user_id, stream_tokens: true})
  });
}
```

### Phase 2: Agent Initialization

**Step 4-5:** Agent connects to MCP server
- Agent receives request at `/v1/stream`
- Creates `AgentManager` instance
- Connects to MCP server via `MultiServerMCPClient`
- Discovers available tools

**Key Code:**
```python
# template-agent/template_agent/src/core/agent.py
async def create_agent(...):
    # Connect to MCP server
    async with MultiServerMCPClient(
        mcp_servers=[{
            "name": "template-mcp-server",
            "url": "http://localhost:5001/mcp/",
            "transport": "streamable_http"
        }]
    ) as mcp_client:
        # Get tools from MCP server
        tools = await mcp_client.get_tools()
        
        # Create LangGraph agent with tools
        agent = create_react_agent(
            model=ChatOllama(model="llama3.2:latest"),
            tools=tools,
            checkpointer=checkpointer
        )
```

### Phase 3: AI Reasoning

**Step 6:** AI decides what to do
- User message + tool list sent to Ollama/Gemini
- AI analyzes the question: "What are the stats for facebook/react?"
- AI reasons: "I need to call `get_github_repo_stats` with parameter `facebook/react`"
- AI generates tool call

**Example Tool Call:**
```json
{
  "type": "ai",
  "content": "",
  "tool_calls": [{
    "name": "get_github_repo_stats",
    "args": {"repository": "facebook/react"},
    "id": "call_123",
    "type": "tool_call"
  }]
}
```

### Phase 4: Tool Execution

**Step 7-9:** Execute GitHub stats tool
- Agent calls MCP server to execute tool
- MCP server validates input
- Makes GitHub API call
- GitHub returns repository data

**Key Code:**
```python
# template-mcp-server/src/tools/github_stats_tool.py
@mcp.tool()
async def get_github_repo_stats(repository: str) -> dict:
    """Get comprehensive statistics for a GitHub repository."""
    
    # Parse owner/repo
    owner, repo = repository.split("/")
    
    # Call GitHub API
    url = f"https://api.github.com/repos/{owner}/{repo}"
    response = requests.get(url)
    data = response.json()
    
    # Extract stats
    return {
        "status": "success",
        "stats": {
            "stars": data["stargazers_count"],
            "forks": data["forks_count"],
            "open_issues": data["open_issues_count"],
            # ... more fields
        }
    }
```

### Phase 5: AI Synthesis

**Step 10-11:** AI creates final response
- Tool result returned to agent
- Agent streams tool result event
- AI receives tool result
- AI generates human-readable response
- Response streamed token by token

**Stream Events:**
```json
{"type":"message","content":{"type":"tool","content":"{...}"}}
{"type":"token","content":"The"}
{"type":"token","content":" facebook"}
{"type":"token","content":"/react"}
{"type":"token","content":" repository"}
{"type":"token","content":" has"}
{"type":"token","content":" 232"}
{"type":"token","content":"K"}
{"type":"token","content":" stars"}
...
{"type":"message","content":{"type":"ai","content":"The facebook/react..."}}
[DONE]
```

### Phase 6: Streaming Back

**Step 12-14:** Response flows to browser
- Agent streams JSON events
- UI backend receives chunks via `.on('data')`
- UI backend forwards chunks to browser
- Browser parses events and updates UI
- User sees response appear in real-time

**Key Code:**
```typescript
// UI Backend streaming
agentResponse.body.on('data', (chunk: Buffer) => {
  reply.raw.write(chunk); // Forward immediately
});
```

```typescript
// Frontend processing
const reader = response.body.getReader();
while (true) {
  const {done, value} = await reader.read();
  buffer += decoder.decode(value);
  
  // Parse each JSON event
  const events = buffer.split('\n\n');
  for (const event of events) {
    const data = JSON.parse(event);
    
    if (data.type === 'token') {
      // Append token to message
      setMessages(prev => appendToken(prev, data.content));
    }
  }
}
```

## Key Technologies

### 1. Model Context Protocol (MCP)
- **Purpose**: Standardized way for AI agents to discover and use tools
- **Transport**: HTTP/SSE/WebSocket (we use `streamable_http`)
- **Benefits**: Tools are decoupled from agent code

### 2. LangGraph
- **Purpose**: Orchestrate AI agent with tools
- **Features**: State management, tool calling, checkpointing
- **Flow**: User → AI → Tool → AI → User

### 3. Streaming (SSE)
- **Purpose**: Real-time response updates
- **Format**: Server-Sent Events (text/event-stream)
- **Benefits**: User sees response as it's generated

### 4. React Agent Pattern
- **Reasoning**: AI analyzes question
- **Action**: AI calls appropriate tool(s)
- **Observation**: AI receives tool results
- **Loop**: Repeat until answer is complete

## Data Flow Summary

```
User Question
    ↓
Browser sends to UI backend
    ↓
UI backend proxies to Agent
    ↓
Agent connects to MCP server (discovers tools)
    ↓
Agent sends question + tools to AI
    ↓
AI decides to call tool(s)
    ↓
Agent executes tool via MCP
    ↓
MCP tool calls external API (GitHub)
    ↓
Tool result returned to Agent
    ↓
Agent sends tool result to AI
    ↓
AI generates final answer (streaming)
    ↓
Tokens stream: Agent → UI Backend → Browser
    ↓
User sees response in real-time
```

## Why This Architecture?

### Separation of Concerns
- **UI**: Handles user interaction, rendering
- **Agent**: Orchestrates AI and tool calling
- **MCP Server**: Provides specialized capabilities
- **External APIs**: Source of data (GitHub)

### Scalability
- Add new tools without modifying agent
- Multiple agents can use same MCP server
- Tools can be deployed separately

### Flexibility
- Swap AI models (Gemini → Ollama)
- Add new data sources
- Different UIs can use same agent

### Developer Experience
- Clear boundaries between components
- Each service has single responsibility
- Easy to test and debug

## Example: Multi-Tool Request

**User asks:** "Compare facebook/react and vuejs/vue dependencies"

**AI's reasoning:**
1. Need stats for both repos
2. Need dependencies for both repos
3. Need to compare results

**Execution:**
1. Call `get_github_repo_stats("facebook/react")`
2. Call `get_github_repo_stats("vuejs/vue")`
3. Call `get_github_dependencies("facebook/react")`
4. Call `get_github_dependencies("vuejs/vue")`
5. Synthesize comparison from all results

**All streamed to user in real-time!** 🚀

