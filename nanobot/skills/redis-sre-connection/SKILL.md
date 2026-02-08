---
name: redis-sre-connection
description: "Diagnose Redis connection issues including pool exhaustion, timeouts, and network problems"
metadata: {"nanobot":{"emoji":"🔌","requires":{"bins":["redis-cli"]}}}
---

# Redis Connection Issues

Diagnose connection pool, timeout, and network connectivity issues.

## Common Connection Problems

### Connection Pool Exhaustion

```python
# Check connected clients
redis_client_list()
# Look for: many connections in idle state
```

**Symptoms:**
- "Cannot assign requested address" errors
- Connection timeouts
- Application failures

### Network Timeouts

```python
# Quick connectivity check
redis_ping()
# Check latency
```

## Diagnostic Commands

```python
# Connected clients analysis
redis_client_list()

# Replication health (for network issues)
redis_replication_info()

# Full server info
redis_info(section="all")
```

## When to Use

1. **Connection refused** → Check redis_ping()
2. **Timeout errors** → Check client list + network
3. **Pool exhaustion** → Check connected clients
4. **Network issues** → Check replication status
