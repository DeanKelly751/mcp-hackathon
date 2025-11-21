# UI - React Frontend with Fastify Backend

## What We Built

A full-stack web interface for interacting with the AI agent:
- **Frontend**: React + TypeScript + Vite (port 5173)
- **Backend**: Fastify + Node.js (port 5003)
- **Features**: Real-time streaming responses, chat history, user interface

## Configuration Changes

### 1. Frontend API URL
**File**: `index.html`

Set the frontend to proxy through the UI backend:
```javascript
window.APP_DATA = {
  apiUrl: "/api",  // Proxies through UI backend, not directly to agent
}
```

### 2. Backend Proxy Configuration
**File**: `vite.config.ts`

Configured Vite dev server to proxy API requests:
```typescript
server: {
  proxy: {
    "/api": {
      target: "http://127.0.0.1:5003",  // UI backend port
      changeOrigin: true,
    },
  },
}
```

### 3. Backend Streaming Fix
**File**: `src/server/controllers/v1/agent.ts`

Fixed streaming by hijacking the Fastify response:
```typescript
// Hijack the reply to handle streaming manually
reply.hijack();

reply.raw.writeHead(200, {
  'Content-Type': 'text/event-stream',
  'Cache-Control': 'no-cache',
  'Connection': 'keep-alive',
});

// Stream data from agent to client
agentResponse.body.on('data', (chunk: Buffer) => {
  reply.raw.write(chunk);
});

agentResponse.body.on('end', () => {
  reply.raw.end();
});
```

### 4. Node.js Environment Loading
**File**: `package.json`

Updated for Node.js 18 compatibility:
```json
{
  "scripts": {
    "dev:server": "nodemon --watch src/server --ext ts --exec \"NODE_OPTIONS='--inspect' tsx -r dotenv/config src/server/index.ts\""
  },
  "dependencies": {
    "dotenv": "^17.2.3",
    "node-fetch": "^3.3.2"
  }
}
```

### 5. Client Router User Data
**File**: `src/server/router/client.router.ts`

Ensured dummy user data is available when auth is disabled:
```typescript
const appData = {
  apiUrl: "/api",
  refreshableToken: "",
};

// For development without auth
if (process.env.AUTH_ENABLED === "false") {
  userData = {
    preferred_username: "johnwickdev",
    email: "johnwick@redhat.com",
    // ... other user fields
  };
}
```

## Environment Configuration

### Required `.env` file
Create `template-ui/.env`:

```bash
# Agent Configuration
AGENT_HOST=http://127.0.0.1:8081

# UI Server Configuration
PORT=5003
HOST=0.0.0.0

# Development Settings
AUTH_ENABLED=false
COOKIE_SIGN=super-secret-cookie-signing-key-minimum-32-chars-long

# Optional: For production with SSO
# SSO_REDIRECT_URI=http://localhost:5003/auth/callback
# SSO_CLIENT_ID=your-client-id
# SSO_CLIENT_SECRET=your-client-secret
# SSO_ISSUER_URL=https://your-sso-provider.com
```

## How to Run

### Prerequisites
- Node.js 18+ and npm
- Agent running on port 8081

### Installation
```bash
cd template-ui
npm install
```

### Start the UI (both frontend and backend)
```bash
npm run dev
```

This starts:
- **Backend server** on `http://localhost:5003` (Fastify)
- **Frontend dev server** on `http://localhost:5173` (Vite)

### Or start them separately

**Backend only:**
```bash
npm run dev:server
```

**Frontend only:**
```bash
npm run dev:client
```

### Access the UI
Open your browser to:
```
http://localhost:5173
```

## How It Works

### Request Flow
1. **User types question** in browser at `localhost:5173`
2. **Frontend sends POST** to `/api/v1/stream` 
3. **Vite dev server proxies** to `localhost:5003/api/v1/stream`
4. **UI backend proxies** to `localhost:8081/v1/stream` (agent)
5. **Agent processes** and uses MCP tools
6. **Response streams back** through the chain
7. **Frontend renders** in real-time with markdown/HTML

### Architecture
```
Browser (5173)
    ↓
Vite Dev Server (proxy)
    ↓
UI Backend (5003)
    ↓
Agent (8081)
    ↓
MCP Server (5001)
    ↓
GitHub API
```

## Features

### Chat Interface
- Real-time streaming responses
- Markdown and HTML rendering
- Code syntax highlighting
- Chat history per thread

### GitHub Tool Demos
Try these questions in the UI:

**GitHub Stats:**
```
What are the stats for facebook/react?
```

**GitHub Dependencies:**
```
What are the dependencies for langchain-ai/langgraph?
```

**Multiplication (example tool):**
```
What is 25 times 17?
```

## Logs

**Backend logs:**
```bash
tail -f server.log
```

**Frontend logs:**
Check browser console (F12)

## Development Notes

- Hot reload enabled for both frontend and backend
- Backend uses `nodemon` to restart on file changes
- Frontend uses Vite HMR (Hot Module Replacement)
- No build step needed for development

