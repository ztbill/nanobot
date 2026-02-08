---
name: redis-sre-performance
description: "Diagnose Redis performance and latency issues including slow queries and throughput problems"
metadata: {"nanobot":{"emoji":"🚀","requires":{"bins":["redis-cli"]}}}
---

# Redis Performance

Diagnose latency, slow queries, and throughput issues.

## Common Performance Issues

### Slow Queries

```python
# Check slowlog
redis_slowlog(limit=10)
# Look for: commands with high execution time
```

**Immediate Actions:**
1. Identify slow commands
2. Check for KEYS/SORT/lua scripts
3. Review execution patterns

### High Latency

```python
# Check server stats
redis_info(section="stats")
# Look for: instantaneous_ops_per_sec

# Check memory
redis_info(section="memory")
# Look for: memory fragmentation
```

## Diagnostic Commands

```python
# Slow queries
redis_slowlog(limit=20)

# Server statistics
redis_info(section="stats")

# Memory analysis
redis_info(section="memory")

# Full info
redis_info(section="all")
```

## When to Use

1. **Slow response** → Check slowlog
2. **High latency** → Check stats + memory
3. **Low throughput** → Check ops/sec
4. **Performance tuning** → Analyze slow commands
