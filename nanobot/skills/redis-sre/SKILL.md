---
name: redis-sre
description: "Complete Redis SRE troubleshooting toolkit - memory, replication, cluster, connection, performance, security"
metadata: {"nanobot":{"emoji":"🔴","requires":{"bins":["redis-cli"]},"always":false}}
---

# Redis SRE Toolkit

Complete Redis troubleshooting and operations toolkit.

## Available Skills

### Diagnostic Skills

| Skill | Description | Use When |
|-------|-------------|----------|
| `redis-sre-memory` | Memory, fragmentation, OOM issues | High memory usage |
| `redis-sre-replication` | Replication lag, failover issues | HA problems |
| `redis-sre-cluster` | Cluster, split-brain issues | Cluster issues |
| `redis-sre-connection` | Connection pool, timeouts | Connection errors |
| `redis-sre-performance` | Slow queries, latency | Performance issues |
| `redis-sre-security` | Auth, ACL, access control | Security issues |

### Search Skills

| Skill | Description | Use When |
|-------|-------------|----------|
| `redis-vector-search` | Semantic search knowledge base | Finding docs |

## Quick Reference

### Memory Issues
```python
redis_info(section="memory")
redis_slowlog(limit=10)
```

### Replication Issues
```python
redis_replication_info()
redis_slowlog(limit=10)
```

### Connection Issues
```python
redis_ping()
redis_client_list()
```

### Performance Issues
```python
redis_info(section="stats")
redis_slowlog(limit=20)
```

## Diagnostic Workflow

1. **Quick Check**: `redis_ping()`
2. **Full Info**: `redis_info(section="all")`
3. **Specific Area**: Use targeted skill
4. **Search Docs**: `vector_search()`

## Related Skills

- Use `redis-vector-search` to find relevant troubleshooting guides
- Each specialized skill has detailed procedures
