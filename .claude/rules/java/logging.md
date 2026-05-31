---
paths:
  - "src/main/java/**/*.java"
  - "src/test/java/**/*.java"
---

# Java Logging Rules

## Object Logging

Goal: log the business object safely and consistently.

Verify:
- Log identifiable domain objects directly only when they have a safe log representation.
- Do not scatter object properties across log arguments.
- Use parameterized logging, not string concatenation.

Bad:
```java
log.info("orderId=" + order.getId() + ", status=" + order.getStatus());
```

Good:
```java
log.info("order={}", order);
```

## Sensitive Data

Goal: logs must not become a second data leak.

Verify:
- Never log secrets, tokens, passwords, credentials, or personal data.
- If an object may expose sensitive or lazy-loaded data, log only a safe id or redacted representation.
- Sanitize untrusted text before logging when log injection is possible.

Bad:
```java
log.info("token={}", accessToken);
```

Good:
```java
log.info("userId={}", user.id());
```

## Error Level

Goal: reserve `error` for actionable operational events.

Verify:
- Use `error` only for operator action, alerting, or incident investigation.
- Do not use `error` for expected domain failures, validation failures, or recoverable flow.
- Log exceptions by passing the exception object, not `e.getMessage()`.
- Use `warn` for degraded but handled states.
- Use `info` for normal business milestones.

Bad:
```java
log.error("failed. message={}", e.getMessage());
```

Good:
```java
log.error("failed", e);
```

## Final Check

- No sensitive or lazy-loaded data can appear through `toString`.
- Every `error` log would be useful as an alert or incident clue.
