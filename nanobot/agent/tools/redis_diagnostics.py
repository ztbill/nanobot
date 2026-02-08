"""Redis diagnostic tools for SRE operations."""

import json
import logging
from enum import Enum
from typing import Any, Optional

from .base import Tool

logger = logging.getLogger(__name__)


class RedisSection(str, Enum):
    """Redis INFO sections."""

    ALL = "all"
    SERVER = "server"
    CLIENTS = "clients"
    MEMORY = "memory"
    PERSISTENCE = "persistence"
    STATS = "stats"
    REPLICATION = "replication"
    CPU = "cpu"
    CLUSTER = "cluster"
    KEYSPACE = "keyspace"


class RedisDiagnosticsTool(Tool):
    """
    Redis diagnostic tool for gathering server information.

    Use this tool to check Redis server status, memory usage,
    client connections, replication status, and more.
    """

    def __init__(
        self, host: str = "localhost", port: int = 6379, password: Optional[str] = None, **kwargs
    ):
        super().__init__(**kwargs)
        self.default_host = host
        self.default_port = port
        self.default_password = password

    @property
    def name(self) -> str:
        return "redis_info"

    @property
    def description(self) -> str:
        return (
            "Get Redis server information including version, memory usage, "
            "connected clients, persistence status, replication info, and more. "
            "Essential for diagnosing Redis performance and availability issues."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "section": {
                    "type": "string",
                    "enum": [s.value for s in RedisSection],
                    "description": "INFO section to retrieve",
                    "default": "all",
                },
                "host": {"type": "string", "description": "Redis host", "default": "localhost"},
                "port": {"type": "integer", "description": "Redis port", "default": 6379},
                "password": {
                    "type": "string",
                    "description": "Redis password (if auth required)",
                    "default": None,
                },
            },
            "required": ["section"],
        }

    async def execute(
        self,
        section: str = "all",
        host: str = "localhost",
        port: int = 6379,
        password: Optional[str] = None,
        **kwargs,
    ) -> str:
        """Execute Redis INFO command."""
        try:
            import redis.asyncio as aioredis

            client = await aioredis.Redis(
                host=host, port=port, password=password, decode_responses=True
            )

            info = await client.info(section)
            await client.close()

            formatted = self._format_info(section, info)
            return formatted

        except ImportError:
            return self._mock_info(section, host, port)
        except Exception as e:
            logger.error(f"Redis INFO failed: {e}")
            return json.dumps(
                {"status": "error", "error": str(e), "host": host, "port": port}, ensure_ascii=False
            )

    def _format_info(self, section: str, info: dict) -> str:
        """Format Redis INFO output."""
        if section == "all":
            key_metrics = {
                "redis_version": info.get("redis_version"),
                "os": info.get("os"),
                "used_memory_human": info.get("used_memory_human"),
                "used_memory_peak_human": info.get("used_memory_peak_human"),
                "connected_clients": info.get("connected_clients"),
                "role": info.get("role"),
                "master_reid_offset": info.get("master_repl_offset"),
                "connected_slaves": info.get("connected_slaves"),
                "uptime_in_days": info.get("uptime_in_days"),
                "instantaneous_ops_per_sec": info.get("instantaneous_ops_per_sec"),
                "keyspace_hits": info.get("keyspace_hits"),
                "keyspace_misses": info.get("keyspace_misses"),
            }
            return json.dumps(
                {"section": "all", "key_metrics": key_metrics, "full_info_available": True},
                ensure_ascii=False,
                indent=2,
            )

        return json.dumps({"section": section, "data": info}, ensure_ascii=False, indent=2)

    def _mock_info(self, section: str, host: str, port: int) -> str:
        """Return mock INFO when redis-py not available."""
        return json.dumps(
            {
                "status": "mock_mode",
                "message": "Redis INFO running in mock mode",
                "section": section,
                "host": host,
                "port": port,
                "hint": "Install redis-py to enable real Redis queries",
            },
            ensure_ascii=False,
        )


class RedisReplicationInfoTool(Tool):
    """Redis replication status tool."""

    @property
    def name(self) -> str:
        return "redis_replication_info"

    @property
    def description(self) -> str:
        return (
            "Check Redis replication status including master/slave role, "
            "replication lag, connected replicas, and sync status. "
            "Essential for verifying high availability setup."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "host": {"type": "string", "default": "localhost"},
                "port": {"type": "integer", "default": 6379},
                "password": {"type": "string", "default": None},
            },
            "required": [],
        }

    async def execute(
        self, host: str = "localhost", port: int = 6379, password: Optional[str] = None, **kwargs
    ) -> str:
        """Check replication status."""
        try:
            import redis.asyncio as aioredis

            client = await aioredis.Redis(
                host=host, port=port, password=password, decode_responses=True
            )

            info = await client.info("replication")
            await client.close()

            role = info.get("role", "unknown")
            if role == "master":
                result = {
                    "role": "master",
                    "connected_slaves": info.get("connected_slaves", 0),
                    "master_repl_offset": info.get("master_repl_offset", 0),
                    "slave_repl_offset": info.get("slave_repl_offset", 0),
                    "slaves": [],
                }
                slaves_key = f"slave{i}"
                i = 0
                while f"slave{i}" in info:
                    result["slaves"].append(
                        {
                            "ip": info.get(f"slave{i}_ip"),
                            "port": info.get(f"slave{i}_port"),
                            "state": info.get(f"slave{i}_state"),
                            "lag": info.get(f"slave{i}_lag"),
                        }
                    )
                    i += 1
            else:
                result = {
                    "role": "slave",
                    "master_host": info.get("master_host"),
                    "master_port": info.get("master_port"),
                    "master_link_status": info.get("master_link_status"),
                    "master_link_down_since_seconds": info.get("master_link_down_since_seconds"),
                    "slave_repl_offset": info.get("slave_repl_offset"),
                    "slave_priority": info.get("slave_priority"),
                    "slave_read_only": info.get("slave_read_only"),
                }

            return json.dumps(
                {"status": "success", "replication": result}, ensure_ascii=False, indent=2
            )

        except ImportError:
            return json.dumps(
                {"status": "mock_mode", "message": "Replication check in mock mode"},
                ensure_ascii=False,
            )
        except Exception as e:
            return json.dumps({"status": "error", "error": str(e)}, ensure_ascii=False)


class RedisClientListTool(Tool):
    """Redis client listing tool."""

    @property
    def name(self) -> str:
        return "redis_client_list"

    @property
    def description(self) -> str:
        return (
            "List connected Redis clients with their addresses, "
            "idle times, commands, and flags. Useful for identifying "
            "client issues, connection leaks, or suspicious connections."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "host": {"type": "string", "default": "localhost"},
                "port": {"type": "integer", "default": 6379},
                "password": {"type": "string", "default": None},
                "client_type": {
                    "type": "string",
                    "enum": ["normal", "master", "slave", "pubsub"],
                    "description": "Filter by client type",
                },
            },
            "required": [],
        }

    async def execute(
        self,
        host: str = "localhost",
        port: int = 6379,
        password: Optional[str] = None,
        client_type: Optional[str] = None,
        **kwargs,
    ) -> str:
        """List Redis clients."""
        try:
            import redis.asyncio as aioredis

            client = await aioredis.Redis(
                host=host, port=port, password=password, decode_responses=True
            )

            clients_output = await client.client_list()
            await client.close()

            clients = []
            for line in clients_output.split("\n"):
                if line:
                    fields = {}
                    for pair in line.split():
                        if "=" in pair:
                            k, v = pair.split("=", 1)
                            fields[k] = v
                    clients.append(fields)

            if client_type:
                clients = [c for c in clients if c.get("flags", "").startswith(client_type[0])]

            return json.dumps(
                {
                    "status": "success",
                    "total_clients": len(clients),
                    "client_type_filter": client_type,
                    "clients": clients[:50],
                },
                ensure_ascii=False,
                indent=2,
            )

        except Exception as e:
            return json.dumps({"status": "error", "error": str(e)}, ensure_ascii=False)


class RedisSlowlogTool(Tool):
    """Redis slowlog analysis tool."""

    @property
    def name(self) -> str:
        return "redis_slowlog"

    @property
    def description(self) -> str:
        return (
            "Analyze Redis slowlog entries to identify performance bottlenecks. "
            "Shows commands that exceeded the slowlog-slower-than threshold."
        )

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "host": {"type": "string", "default": "localhost"},
                "port": {"type": "integer", "default": 6379},
                "password": {"type": "string", "default": None},
                "limit": {
                    "type": "integer",
                    "description": "Number of slowlog entries to retrieve",
                    "default": 10,
                    "minimum": 1,
                    "maximum": 100,
                },
            },
            "required": [],
        }

    async def execute(
        self,
        host: str = "localhost",
        port: int = 6379,
        password: Optional[str] = None,
        limit: int = 10,
        **kwargs,
    ) -> str:
        """Get slowlog entries."""
        try:
            import redis.asyncio as aioredis

            client = await aioredis.Redis(
                host=host, port=port, password=password, decode_responses=True
            )

            slowlog = await client.slowlog_get(limit)
            await client.close()

            entries = []
            for entry in slowlog:
                entries.append(
                    {
                        "id": entry.get("id"),
                        "start_time": entry.get("start_time"),
                        "duration_us": entry.get("duration"),
                        "command": " ".join(entry.get("command", [])),
                        "client": entry.get("client_info"),
                    }
                )

            return json.dumps(
                {"status": "success", "entries_returned": len(entries), "slowlog": entries},
                ensure_ascii=False,
                indent=2,
            )

        except Exception as e:
            return json.dumps({"status": "error", "error": str(e)}, ensure_ascii=False)


class RedisPingTool(Tool):
    """Redis ping tool for connectivity check."""

    @property
    def name(self) -> str:
        return "redis_ping"

    @property
    def description(self) -> str:
        return "Check Redis connectivity with PING command."

    @property
    def parameters(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "host": {"type": "string", "default": "localhost"},
                "port": {"type": "integer", "default": 6379},
                "password": {"type": "string", "default": None},
            },
            "required": [],
        }

    async def execute(
        self, host: str = "localhost", port: int = 6379, password: Optional[str] = None, **kwargs
    ) -> str:
        """Ping Redis server."""
        try:
            import redis.asyncio as aioredis

            client = await aioredis.Redis(
                host=host, port=port, password=password, decode_responses=True
            )

            pong = await client.ping()
            latency = await client.ping()
            await client.close()

            return json.dumps(
                {
                    "status": "success",
                    "pong": bool(pong),
                    "latency_ms": latency.total_seconds() * 1000
                    if hasattr(latency, "total_seconds")
                    else "N/A",
                    "host": host,
                    "port": port,
                },
                ensure_ascii=False,
            )

        except Exception as e:
            return json.dumps(
                {"status": "error", "error": str(e), "host": host, "port": port}, ensure_ascii=False
            )
