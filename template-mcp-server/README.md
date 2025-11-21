# MCP Server - Custom GitHub Tools

## What We Built

This MCP server hosts custom tools that the AI agent can use. We added two GitHub-related tools:

### 1. GitHub Repository Stats Tool
**Tool Name**: `get_github_repo_stats`

**Purpose**: Fetches comprehensive statistics for any public GitHub repository.

**Input**: Repository in format `owner/repo` (e.g., `facebook/react`)

**Output**:
- ⭐ Stars, forks, watchers
- 📊 Open/closed issues and pull requests
- 👥 Subscriber count
- 📅 Creation and last update dates
- 🏷️ Primary language
- 📝 Repository description
- 🔗 Clone URLs and homepage

**File**: `template_mcp_server/src/tools/github_stats_tool.py`

### 2. GitHub Dependency Scanner Tool
**Tool Name**: `get_github_dependencies`

**Purpose**: Scans a GitHub repository for its dependencies across different ecosystems.

**Input**: Repository in format `owner/repo`

**Output**: Dependencies organized by ecosystem:
- 📦 **Python**: `requirements.txt`, `pyproject.toml`, `setup.py`
- 📦 **Node.js**: `package.json`
- 📦 **Ruby**: `Gemfile`
- 📦 **Go**: `go.mod`
- 📦 **Rust**: `Cargo.toml`
- 📦 **Java/Maven**: `pom.xml`

**File**: `template_mcp_server/src/tools/github_dependencies_tool.py`

## Configuration Changes

### Transport Protocol
Updated `template_mcp_server/src/settings.py`:
- Changed default transport from `"http"` to `"streamable-http"`
- This ensures compatibility with the LangChain MCP adapter used by the agent

### Tool Registration
Updated `template_mcp_server/src/mcp.py`:
```python
from template_mcp_server.src.tools.github_stats_tool import get_github_repo_stats
from template_mcp_server.src.tools.github_dependencies_tool import get_github_dependencies

# Registered both tools
self.mcp.tool()(get_github_repo_stats)
self.mcp.tool()(get_github_dependencies)
```

## How to Run

### Prerequisites
- Python 3.11+
- Virtual environment activated

### Installation
```bash
cd template-mcp-server
pip install -e .
```

### Start the Server
```bash
python -m template_mcp_server.src.main
```

The server will start on:
- **HTTP**: `http://localhost:5001`
- **MCP Endpoint**: `http://localhost:5001/mcp/`

### Verify It's Running
```bash
curl http://localhost:5001/
# Should return: {"message":"Template MCP Server"}
```

## Available Tools

Once running, the MCP server exposes 5 tools:
1. `multiply_numbers` - Example tool for multiplication
2. `get_code_review` - Code review suggestions
3. `get_redhat_logo` - Returns Red Hat logo
4. `get_github_repo_stats` - ⭐ **Custom GitHub stats tool**
5. `get_github_dependencies` - ⭐ **Custom dependency scanner tool**

## API Notes

The GitHub tools use the public GitHub API (unauthenticated):
- Rate limit: 60 requests/hour per IP
- For higher limits, you can add a GitHub token (not implemented in this demo)

