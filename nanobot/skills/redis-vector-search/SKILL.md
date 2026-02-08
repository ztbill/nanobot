---
name: redis-vector-search
description: "Search Redis SRE knowledge base using semantic vector search for troubleshooting guides"
metadata: {"nanobot":{"emoji":"🔍","requires":{"env":["REDIS_URL"]}}}
---

# Vector Search

Search Redis SRE knowledge base with semantic understanding.

## Usage

```python
# Basic search
vector_search(
    query="Redis memory fragmentation solutions",
    category="troubleshooting",
    limit=5
)

# With version filter
vector_search(
    query="Cluster failover procedure",
    version="7.8",
    distance_threshold=0.7
)

# Hybrid search (vector + text)
vector_search(
    query="Replication lag sync",
    hybrid_search=True
)
```

## Categories

- **incident** - Emergency procedures
- **troubleshooting** - Issue resolution
- **runbook** - Operational guides
- **monitoring** - Alerting guides

## Tips

1. Use specific queries for better results
2. Filter by category for focused results
3. Adjust distance_threshold for precision
4. Use version filter for relevant docs

## When to Use

1. **Unknown issue** → Search troubleshooting guides
2. **Specific error** → Search with error message
3. **Operational task** → Search runbooks
4. **Best practices** → Search best_practices
