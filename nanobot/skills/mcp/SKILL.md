---
name: mcp
description: "Connect to MCP (Model Context Protocol) servers for additional tools and capabilities"
metadata: {"nanobot":{"emoji":"🔌"}}
---

# MCP (Model Context Protocol)

Connect to external MCP servers to access extended capabilities and tools.

## Available Tools

### List Tools

```python
# List all configured MCP servers and their tools
mcp_list_tools()

# List tools from a specific server
mcp_list_tools(server="github")
```

### Call MCP Tool

```python
# Call a tool on an MCP server
mcp_call(
    server="github",
    tool="search_repositories",
    arguments={"query": "redis", "limit": 5}
)
```

### Server Management

```python
# List configured servers
mcp_server(action="list")

# Check server status
mcp_server(action="status", server="github")

# Test connection
mcp_server(action="test", server="github")
```

## Configuration

Configure MCP servers in `~/.nanobot/config.json`:

```json
{
  "mcpServers": {
    "memory": {
      "command": "uv",
      "args": ["tool", "run", "--from", "agent-memory-server", "agent-memory", "mcp"],
      "env": {"REDIS_URL": "redis://localhost:6379"}
    },
    "github": {
      "command": "mcp-server-github",
      "env": {"GITHUB_API_TOKEN": "${GITHUB_API_TOKEN}"}
    },
    "custom-http": {
      "url": "http://localhost:8080/mcp",
      "transport": "streamable_http",
      "headers": {"Authorization": "Bearer ${TOKEN}"}
    }
  }
}
```

## Transport Modes

### Stdio (Local)

For local subprocess MCP servers:
```json
{
  "server-name": {
    "command": "uv",
    "args": ["tool", "run", "--from", "package-name", "command-name", "mcp"],
    "env": {"VAR_NAME": "${ENV_VAR}"}
  }
}
```

### HTTP/SSE (Remote)

For remote HTTP MCP servers:
```json
{
  "server-name": {
    "url": "http://localhost:8080/mcp",
    "transport": "streamable_http",
    "headers": {"Authorization": "Bearer ${TOKEN}"}
  }
}
```

## Usage Tips

1. **List tools first** - Use `mcp_list_tools()` to discover available tools
2. **Check server status** - Verify server is configured with `mcp_server(action="status")`
3. **Environment variables** - Use `${VAR_NAME}` syntax for sensitive values
4. **Tool naming** - Tools are prefixed with server name in tool calls

## When to Use

1. **Need GitHub integration** → Use GitHub MCP server
2. **Need memory capabilities** → Use memory MCP server
3. **Custom tools available** → Use configured MCP servers
4. **Extended functionality** → Explore available MCP servers
