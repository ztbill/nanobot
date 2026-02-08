---
name: redis-sre-cluster
description: "Diagnose Redis Cluster issues including split-brain, slot migration, and node health"
metadata: {"nanobot":{"emoji":"🕸️","requires":{"bins":["redis-cli"]}}}
---

# Redis Cluster

Diagnose cluster topology, split-brain, and node health issues.

## Common Cluster Issues

### Split-Brain / Network Partition

```python
# Check replication status (master/master)
redis_replication_info()
# Look for: multiple masters, role conflicts
```

**Symptoms:**
- Multiple nodes claiming master role
- Data inconsistency
- Conflicting writes

### Slot Migration Issues

```python
# Check cluster nodes
redis_info(section="cluster")
```

**Symptoms:**
- Slots stuck in migrating/importing state
- Key redirection errors

## Diagnostic Commands

```python
# Full cluster info
redis_info(section="cluster")

# Replication health
redis_replication_info()

# Connected clients
redis_client_list()
```

## When to Use

1. **Cluster down** → Check node roles and status
2. **Split-brain** → Check for multiple masters
3. **Migration issues** → Check slot ownership
4. **Node failures** → Check cluster health
