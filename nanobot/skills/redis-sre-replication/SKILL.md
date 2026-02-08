---
name: redis-sre-replication
description: "Diagnose and resolve Redis replication issues, lag problems, and failover procedures"
metadata: {"nanobot":{"emoji":"🔄","requires":{"bins":["redis-cli"]}}}
---

# Redis Replication

Use `redis_replication_info` to check master/slave status.

## Common Replication Issues

### Replication Lag

```python
# Check replication status
redis_replication_info()
# Look for: lag > 30 seconds
```

**Immediate Actions:**
1. Check slow commands: `redis_slowlog(limit=10)`
2. Check network latency between nodes
3. Reduce write load temporarily

### Master/Slave Disconnection

```python
# Check replication info
redis_replication_info()
# Look for: master_link_status != "up"
```

**Immediate Actions:**
1. Check network connectivity
2. Verify master is running
3. Check replication backlog size

## Diagnostic Commands

```python
# Full replication status
redis_replication_info()

# Check connected clients (possible overload)
redis_client_list()

# Check slow operations
redis_slowlog(limit=10)
```

## When to Use

1. **Read stale data** → Check replication lag
2. **HA issues** → Check master/slave status
3. **Failover problems** → Check replication health
4. **Data consistency** → Check replication status
