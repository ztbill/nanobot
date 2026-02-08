---
name: redis-sre-security
description: "Diagnose Redis security issues including authentication, ACL, and access control problems"
metadata: {"nanobot":{"emoji":"🔒","requires":{"bins":["redis-cli"]}}}
---

# Redis Security

Diagnose authentication, ACL, and access control issues.

## Common Security Issues

### Authentication Failures

```python
# Test connectivity with auth
redis_ping(password="wrong_password")
# Returns: NOAUTH Authentication required
```

### ACL Problems

```python
# Check client list for ACL info
redis_client_list()
# Look for: user=xxx flags=...
```

## Diagnostic Commands

```python
# Test authentication
redis_ping()

# Check clients and ACLs
redis_client_list()

# Full server info
redis_info(section="server")
```

## When to Use

1. **Auth errors** → Test redis_ping()
2. **ACL issues** → Check client list
3. **Access denied** → Verify configuration
4. **Security audit** → Check all access patterns
