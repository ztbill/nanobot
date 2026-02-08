---
name: redis-sre-memory
description: "Diagnose and resolve Redis memory issues including fragmentation, OOM, and eviction policies"
metadata: {"nanobot":{"emoji":"💾","requires":{"bins":["redis-cli"]}}}
---

# Redis Memory Issues

Use `redis_info` and `redis_slowlog` to diagnose memory problems.

## Common Memory Problems

### Fragmentation

```python
# Check fragmentation ratio
redis_info(section="memory")
# Look for: mem_fragmentation_ratio > 1.5
```

**Remediation:**
```bash
redis-cli memory purge
redis-cli memory defrag
```

### Out of Memory (OOM)

```python
# Check memory usage
redis_info(section="memory")
# Look for: used_memory_human approaching maxmemory
```

**Remediation:**
```bash
redis-cli config set maxmemory-policy allkeys-lru
```

### Slow Queries Due to Memory

```python
# Check slow queries
redis_slowlog(limit=10)
```

## Diagnostic Commands

```python
# Full memory analysis
redis_info(section="memory")

# Check for memory leaks
redis_info(section="clients")

# Analyze slow operations
redis_slowlog(limit=20)
```

## When to Use

1. **High memory usage** → Check `redis_info(section="memory")`
2. **Performance degradation** → Check slowlog + memory
3. **OOM errors** → Check maxmemory policy + eviction
4. **Fragmentation** → Check fragmentation ratio
