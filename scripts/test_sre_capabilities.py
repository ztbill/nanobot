#!/usr/bin/env python3
"""Test script for Redis SRE capabilities in nanobot."""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


async def test_vector_search():
    """Test vector search tool."""
    print("Testing VectorSearchTool...")
    try:
        from nanobot.agent.tools.vector_search import VectorSearchTool

        tool = VectorSearchTool(redis_url="redis://localhost:6379", index_name="sre_knowledge")

        schema = tool.to_schema()
        assert schema["type"] == "function"
        assert schema["function"]["name"] == "vector_search"
        print("  ✓ VectorSearchTool schema is valid")

        result = await tool.execute(
            query="Redis connection timeout handling", category="troubleshooting", limit=5
        )
        result_obj = json.loads(result)
        assert "status" in result_obj
        print(f"  ✓ Vector search executed: {result_obj.get('status', 'unknown')}")

        return True
    except Exception as e:
        print(f"  ✗ VectorSearchTool test failed: {e}")
        return False


async def test_vector_ingest():
    """Test vector ingest tool."""
    print("\nTesting VectorIngestTool...")
    try:
        from nanobot.agent.tools.vector_search import VectorIngestTool

        tool = VectorIngestTool(redis_url="redis://localhost:6379")
        result_obj = json.loads(result)
        assert "status" in result_obj
        print(f"  ✓ Vector ingest executed: {result_obj.get('status', 'unknown')}")

        return True
    except Exception as e:
        print(f"  ✗ VectorIngestTool test failed: {e}")
        return False


async def test_redis_diagnostics():
    """Test Redis diagnostic tools."""
    print("\nTesting Redis diagnostic tools...")
    try:
        from nanobot.agent.tools.redis_diagnostics import (
            RedisDiagnosticsTool,
            RedisPingTool,
            RedisReplicationInfoTool,
        )

        ping_tool = RedisPingTool()
        schema = ping_tool.to_schema()
        assert schema["function"]["name"] == "redis_ping"
        print("  ✓ RedisPingTool schema is valid")

        info_tool = RedisDiagnosticsTool()
        schema = info_tool.to_schema()
        assert schema["function"]["name"] == "redis_info"
        print("  ✓ RedisDiagnosticsTool schema is valid")

        result = await ping_tool.execute()
        result_obj = json.loads(result)
        assert "status" in result_obj
        print(f"  ✓ Redis ping executed: {result_obj.get('status', 'unknown')}")

        return True
    except Exception as e:
        print(f"  ✗ Redis diagnostics test failed: {e}")
        return False


async def test_mcp_tools():
    """Test MCP tools."""
    print("\nTesting MCP tools...")
    try:
        from nanobot.agent.tools.mcp import (
            MCPTool,
            MCPListToolsTool,
            MCPServerTool,
        )

        mcp_tool = MCPTool()
        schema = mcp_tool.to_schema()
        assert schema["function"]["name"] == "mcp_call"
        print("  ✓ MCPTool schema is valid")

        list_tool = MCPListToolsTool()
        schema = list_tool.to_schema()
        assert schema["function"]["name"] == "mcp_list_tools"
        print("  ✓ MCPListToolsTool schema is valid")

        server_tool = MCPServerTool()
        schema = server_tool.to_schema()
        assert schema["function"]["name"] == "mcp_server"
        print("  ✓ MCPServerTool schema is valid")

        result = await server_tool.execute(action="list")
        result_obj = json.loads(result)
        assert "status" in result_obj
        print(f"  ✓ MCP server list executed: {result_obj.get('status', 'unknown')}")

        return True
    except Exception as e:
        print(f"  ✗ MCP tools test failed: {e}")
        return False


async def test_skills():
    """Test skill loading."""
    print("\nTesting skill loading...")
    try:
        from nanobot.agent.skills import SkillsLoader

        loader = SkillsLoader()
        skills = loader.list_skills()

        print(f"  ✓ Found {len(skills)} skills")
        for skill in skills:
            print(f"    - {skill['name']}")

        return True
    except Exception as e:
        print(f"  ✗ Skills loading test failed: {e}")
        return False


async def test_config():
    """Test configuration."""
    print("\nTesting configuration...")
    try:
        from nanobot.config.schema import Config, VectorSearchConfig, MCPConfig

        vec_config = VectorSearchConfig()
        assert vec_config.enabled == True
        assert vec_config.index_name == "sre_knowledge"
        print("  ✓ VectorSearchConfig is valid")

        mcp_config = MCPConfig()
        assert mcp_config.enabled == True
        print("  ✓ MCPConfig is valid")

        return True
    except Exception as e:
        print(f"  ✗ Configuration test failed: {e}")
        return False


async def main():
    """Run all tests."""
    print("=" * 60)
    print("Redis SRE Capabilities Test Suite")
    print("=" * 60)

    results = []

    results.append(("Vector Search", await test_vector_search()))
    results.append(("Vector Ingest", await test_vector_ingest()))
    results.append(("Redis Diagnostics", await test_redis_diagnostics()))
    results.append(("MCP Tools", await test_mcp_tools()))
    results.append(("Skills Loading", await test_skills()))
    results.append(("Configuration", await test_config()))

    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)

    passed = 0
    failed = 0

    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"  {status}: {name}")
        if success:
            passed += 1
        else:
            failed += 1

    print(f"\nTotal: {passed} passed, {failed} failed")

    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
