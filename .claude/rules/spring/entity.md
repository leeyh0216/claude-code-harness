---
paths:
  - "src/main/java/**/domain/**/*.java"
  - "src/main/java/**/infra/**/*.java"
---

# Spring Entity Rules

Apply only to `@Entity` classes or classes intended as JPA entities. In this codebase, entities are also domain objects.

## Construction

Goal: satisfy JPA requirements without weakening business creation.

Verify:
- Use Lombok `@NoArgsConstructor(access = AccessLevel.PROTECTED)` for the JPA constructor.
- Business creation uses a static factory or named creation method.
- Required invariants are satisfied at creation time.
- Business creation does not accept id, auditing fields, or persistence-only fields.
- Entity classes, persistent fields, and persistent methods are not `final`.

Bad:
```java
@Entity
class Order {
    public Order() {}
}
```

Good:
```java
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@Entity
class Order {
    public static Order create(CustomerId customerId, Money amount) {
        return new Order(customerId, amount);
    }
}
```

## Domain Behavior

Goal: keep entity state changes inside the entity.

Verify:
- Entities own state transitions, calculations, and validation.
- Services handle transaction boundaries, repository calls, and external coordination.
- State changes use meaningful domain methods, not setters.

Bad:
```java
order.setStatus(OrderStatus.CANCELED);
```

Good:
```java
order.cancel();
```

## Associations

Goal: keep entity graphs explicit and safe.

Verify:
- Every JPA association explicitly sets `fetch = FetchType.LAZY`.
- Lazy associations are not included in `toString` or logging.
- Associations are not mutated directly from outside the entity.
- Bidirectional associations are kept consistent through helper methods.
- Aggregate consistency is enforced inside entity methods.

Bad:
```java
@ManyToOne
private Customer customer;
```

Good:
```java
@ManyToOne(fetch = FetchType.LAZY)
private Customer customer;
```

## Final Check

- The entity can only be created in a valid business state.
- Entity state cannot be changed through meaningless setters.
- Lazy association access is intentional, not accidental.
