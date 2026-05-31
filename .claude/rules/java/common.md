---
paths:
  - "src/main/java/**/*.java"
---

# Java Common Rules

## Domain Behavior

Goal: keep business decisions in domain objects, not procedural services.

Verify:
- Domain rules live in domain objects.
- Services coordinate transaction boundaries, repositories, and external dependencies.
- State transitions, calculations, and validation are domain model methods.

Bad:
```java
orderService.cancel(order);
```

Good:
```java
order.cancel();
```

## Object Creation

Goal: create objects in a complete and valid state.

Verify:
- Required state is provided at creation time.
- Invalid parameters fail object creation.
- Required state is not filled later through setters.
- Named static factories are preferred when creation has meaning.
- 4+ creation parameters use a builder, parameter object, or command object.

Bad:
```java
Order order = new Order(orderId);
order.setAmount(amount);
```

Good:
```java
Order order = Order.create(orderId, Money.of(amount, currency));
```

## Type Modeling

Goal: make domain concepts explicit in types.

Verify:
- Repeated primitive/string domain concepts become value objects.
- Fixed status, type, and strategy sets use enum.
- Enums may own fields and behavior when policy belongs near the type.
- Closed subtype sets may use sealed interfaces/classes.

Bad:
```java
"PAID".equals(orderStatus)
```

Good:
```java
orderStatus == OrderStatus.PAID
```

## Exceptions

Goal: preserve failure meaning and root cause.

Verify:
- Translated exceptions preserve the cause.
- Domain exceptions use domain language.
- Empty catch blocks are not allowed.
- Generic cause-less `RuntimeException` wrapping is not allowed.

Bad:
```java
throw new RuntimeException("failed");
```

Good:
```java
throw new SettlementFileReadException(fileId, e);
```

## Final Check

- Domain logic did not move into service code.
- Objects cannot exist in an invalid required-state gap.
- Primitive obsession is not repeated across method signatures.
