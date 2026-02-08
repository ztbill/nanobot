"""MCP (Model Context Protocol) client tools."""

import json
import logging
from typing import Any, Optional
from enum import Enum

from .base import Tool

logger = logging.getLogger(__name__)


class MCPTransportType(str, Enum):
    """MCP transport types."""

    STDIO = "stdio"
    SSE = "sse"
    STREAMABLE_HTTP = "streamable_http"


class MCPTool(Tool):
    """
    MCP client tool for connecting to external MCP servers.

    MCP servers provide additional tools and capabilities that can be
    accessed through this interface. Configure servers in the config file.
    """

    @property
    def name(self) -> str:
        return "mcp_call"

    @property
    def description(self) -> str:
        return (
            "Call a tool on a configured MCP (Model Context Protocol) server. "
            "MCP servers provide extended capabilities beyond built-in tools. "
            "Use mcp_list_tools to discover available tools first."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "server": {
                    "type": "string",
                    "description": "MCP server name (configured in settings)",
                },
                "tool": {"type": "string", "description": "Tool name to call on the MCP server"},
                "arguments": {
                    "type": "object",
                    "description": "Arguments to pass to the MCP tool",
                    "default": {},
                },
            },
            "required": ["server", "tool"],
        }

    async def execute(self, server: str, tool: str, arguments: dict = None, **kwargs) -> str:
        """
        Execute an MCP tool call.

        Args:
            server: MCP server name
            tool: Tool name
            arguments: Tool arguments

        Returns:
            JSON result from MCP server
        """
        try:
            from mcp import ClientSession
            from mcp.client.stdio import stdio_client, StdioServerParameters
            from mcp.client.sse import sse_client
            from mcp.client.streamable_http import streamablehttp_client

            config = self._get_server_config(server)
            if not config:
                return json.dumps(
                    {
                        "status": "error",
                        "error": f"MCP server '{server}' not configured",
                        "available_servers": self._list_configured_servers(),
                    },
                    ensure_ascii=False,
                )

            result = await self._call_mcp_tool(config, tool, arguments or {})

            return json.dumps(
                {"status": "success", "server": server, "tool": tool, "result": result},
                ensure_ascii=False,
                indent=2,
            )

        except ImportError as e:
            return json.dumps(
                {
                    "status": "error",
                    "error": "MCP client not installed",
                    "hint": "Install mcp package: pip install mcp",
                    "details": str(e),
                },
                ensure_ascii=False,
            )
        except Exception as e:
            logger.error(f"MCP tool call failed: {e}")
            return json.dumps(
                {"status": "error", "error": str(e), "server": server, "tool": tool},
                ensure_ascii=False,
            )

    def _get_server_config(self, server: str) -> Optional[dict]:
        """Get MCP server configuration from settings."""
        try:
            from nanobot.config.schema import settings

            mcp_servers = getattr(settings, "mcp_servers", {})
            return mcp_servers.get(server)
        except Exception:
            return None

    def _list_configured_servers(self) -> list:
        """List configured MCP servers."""
        try:
            from nanobot.config.schema import settings

            mcp_servers = getattr(settings, "mcp_servers", {})
            return list(mcp_servers.keys())
        except Exception:
            return []

    async def _call_mcp_tool(self, config: dict, tool: str, arguments: dict) -> Any:
        """Execute MCP tool call with transport handling."""
        command = config.get("command")
        url = config.get("url")
        transport = config.get("transport", "streamable_http")

        if command:
            return await self._stdio_call(
                command, config.get("args", []), config.get("env", {}), tool, arguments
            )
        elif url:
            if transport == "sse":
                return await self._sse_call(url, config.get("headers", {}), tool, arguments)
            else:
                return await self._http_call(url, config.get("headers", {}), tool, arguments)
        else:
            raise ValueError("MCP server must have 'command' or 'url' configured")

    async def _stdio_call(
        self, command: str, args: list, env: dict, tool: str, arguments: dict
    ) -> Any:
        """Execute MCP tool via stdio transport."""
        try:
            server_params = StdioServerParameters(
                command=command, args=args, env=env if env else None
            )

            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    result = await session.call_tool(tool, arguments)
                    return self._extract_result_content(result)

        except Exception as e:
            logger.error(f"MCP stdio call failed: {e}")
            raise

    async def _sse_call(self, url: str, headers: dict, tool: str, arguments: dict) -> Any:
        """Execute MCP tool via SSE transport."""
        try:
            async with sse_client(url, headers=headers) as (read, write):
                async with ClientSession(read, write) as session:
                    result = await session.call_tool(tool, arguments)
                    return self._extract_result_content(result)

        except Exception as e:
            logger.error(f"MCP SSE call failed: {e}")
            raise

    async def _http_call(self, url: str, headers: dict, tool: str, arguments: dict) -> Any:
        """Execute MCP tool via HTTP transport."""
        try:
            async with streamablehttp_client(url, headers=headers) as (read, write, _):
                async with ClientSession(read, write) as session:
                    result = await session.call_tool(tool, arguments)
                    return self._extract_result_content(result)

        except Exception as e:
            logger.error(f"MCP HTTP call failed: {e}")
            raise

    def _extract_result_content(self, result) -> Any:
        """Extract content from MCP tool result."""
        if hasattr(result, "content"):
            contents = []
            for item in result.content:
                if hasattr(item, "text"):
                    contents.append(item.text)
                elif hasattr(item, "data"):
                    contents.append(str(item.data))
                elif hasattr(item, "type"):
                    contents.append({"type": item.type, "data": str(item.data)})
            return contents if contents else [str(result)]
        return str(result)


class MCPListToolsTool(Tool):
    """Tool for listing available MCP tools."""

    @property
    def name(self) -> str:
        return "mcp_list_tools"

    @property
    def description(self) -> str:
        return (
            "List available tools on a configured MCP server. "
            "Use this to discover what tools are available and their descriptions."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "server": {
                    "type": "string",
                    "description": "MCP server name (optional, lists all if not specified)",
                }
            },
            "required": [],
        }

    async def execute(self, server: Optional[str] = None, **kwargs) -> str:
        """List MCP server tools."""
        try:
            from mcp import ClientSession
            from mcp.client.stdio import stdio_client, StdioServerParameters

            if server:
                config = self._get_server_config(server)
                if not config:
                    return json.dumps(
                        {"status": "error", "error": f"MCP server '{server}' not configured"},
                        ensure_ascii=False,
                    )

                tools = await self._list_server_tools(config)
                return json.dumps(
                    {"status": "success", "server": server, "tools": tools},
                    ensure_ascii=False,
                    indent=2,
                )
            else:
                servers = self._list_configured_servers()
                all_tools = {}
                for srv in servers:
                    config = self._get_server_config(srv)
                    if config:
                        all_tools[srv] = await self._list_server_tools(config)

                return json.dumps(
                    {"status": "success", "servers": servers, "tools": all_tools},
                    ensure_ascii=False,
                    indent=2,
                )

        except ImportError:
            return json.dumps(
                {
                    "status": "error",
                    "error": "MCP client not installed",
                    "hint": "Install mcp package: pip install mcp",
                },
                ensure_ascii=False,
            )
        except Exception as e:
            logger.error(f"MCP list tools failed: {e}")
            return json.dumps({"status": "error", "error": str(e)}, ensure_ascii=False)

    def _get_server_config(self, server: str) -> Optional[dict]:
        """Get MCP server configuration."""
        try:
            from nanobot.config.schema import settings

            mcp_servers = getattr(settings, "mcp_servers", {})
            return mcp_servers.get(server)
        except Exception:
            return None

    def _list_configured_servers(self) -> list:
        """List configured MCP servers."""
        try:
            from nanobot.config.schema import settings

            mcp_servers = getattr(settings, "mcp_servers", {})
            return list(mcp_servers.keys())
        except Exception:
            return []

    async def _list_server_tools(self, config: dict) -> list:
        """List tools from an MCP server."""
        command = config.get("command")
        url = config.get("url")

        if not command and not url:
            return []

        try:
            if command:
                server_params = StdioServerParameters(
                    command=command, args=config.get("args", []), env=config.get("env", {})
                )
                async with stdio_client(server_params) as (read, write):
                    async with ClientSession(read, write) as session:
                        tools_result = await session.list_tools()
                        return [
                            {
                                "name": t.name,
                                "description": t.description,
                                "inputSchema": t.inputSchema,
                            }
                            for t in tools_result.tools
                        ]
            else:
                transport = config.get("transport", "streamable_http")
                headers = config.get("headers", {})

                if transport == "sse":
                    async with sse_client(url, headers=headers) as (read, write):
                        async with ClientSession(read, write) as session:
                            tools_result = await session.list_tools()
                            return [t.name for t in tools_result.tools]
                else:
                    async with streamablehttp_client(url, headers=headers) as (read, write, _):
                        async with ClientSession(read, write) as session:
                            tools_result = await session.list_tools()
                            return [t.name for t in tools_result.tools]

        except Exception as e:
            logger.error(f"Failed to list MCP tools: {e}")
            return []


class MCPServerTool(Tool):
    """Tool for managing MCP server connections."""

    @property
    def name(self) -> str:
        return "mcp_server"

    @property
    def description(self) -> str:
        return (
            "Manage MCP server connections. List configured servers, "
            "check connection status, or test connectivity."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["list", "status", "test"],
                    "description": "Action to perform",
                    "default": "list",
                },
                "server": {"type": "string", "description": "Server name for status/test actions"},
            },
            "required": ["action"],
        }

    async def execute(self, action: str = "list", server: Optional[str] = None, **kwargs) -> str:
        """Manage MCP servers."""
        try:
            servers = self._list_configured_servers()

            if action == "list":
                return json.dumps(
                    {
                        "status": "success",
                        "action": "list",
                        "servers": servers,
                        "count": len(servers),
                    },
                    ensure_ascii=False,
                    indent=2,
                )

            elif action == "status":
                if not server:
                    return json.dumps(
                        {"status": "error", "error": "Server name required for status action"},
                        ensure_ascii=False,
                    )

                if server not in servers:
                    return json.dumps(
                        {
                            "status": "error",
                            "error": f"Server '{server}' not configured",
                            "available_servers": servers,
                        },
                        ensure_ascii=False,
                    )

                config = self._get_server_config(server)
                return json.dumps(
                    {
                        "status": "success",
                        "action": "status",
                        "server": server,
                        "config": {
                            "command": config.get("command"),
                            "url": config.get("url"),
                            "transport": config.get("transport"),
                            "has_env": bool(config.get("env")),
                            "has_headers": bool(config.get("headers")),
                        },
                    },
                    ensure_ascii=False,
                    indent=2,
                )

            elif action == "test":
                if not server:
                    return json.dumps(
                        {"status": "error", "error": "Server name required for test action"},
                        ensure_ascii=False,
                    )

                if server not in servers:
                    return json.dumps(
                        {"status": "error", "error": f"Server '{server}' not configured"},
                        ensure_ascii=False,
                    )

                return json.dumps(
                    {
                        "status": "success",
                        "action": "test",
                        "server": server,
                        "message": "Connection test requires running the server",
                        "hint": f"Use mcp_list_tools(server='{server}') to test connection",
                    },
                    ensure_ascii=False,
                )

            return json.dumps(
                {"status": "error", "error": f"Unknown action: {action}"}, ensure_ascii=False
            )

        except Exception as e:
            logger.error(f"MCP server action failed: {e}")
            return json.dumps({"status": "error", "error": str(e)}, ensure_ascii=False)

    def _get_server_config(self, server: str) -> Optional[dict]:
        """Get MCP server configuration."""
        try:
            from nanobot.config.schema import settings

            mcp_servers = getattr(settings, "mcp_servers", {})
            return mcp_servers.get(server)
        except Exception:
            return None

    def _list_configured_servers(self) -> list:
        """List configured MCP servers."""
        try:
            from nanobot.config.schema import settings

            mcp_servers = getattr(settings, "mcp_servers", {})
            return list(mcp_servers.keys())
        except Exception:
            return []
