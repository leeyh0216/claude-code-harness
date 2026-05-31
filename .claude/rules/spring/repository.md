---
paths:
  - "src/main/java/**/infra/**/*.java"
---

# Spring Repository Rules

Apply to Spring Data JPA repositories, custom repositories, and query implementations.

## Responsibility

Goal: keep repositories limited to persistence and query work.

Verify:
- Repositories contain no domain rules or state-change workflow.
- Repository default methods do not hide service logic.
- Domain rules stay in entities, value objects, or domain operations.

Bad:
```java
default void cancel(Order order) {
    order.cancel();
    save(order);
}
```

Good:
```java
Optional<Order> findById(OrderId orderId);
```

## Query

Goal: make query intent explicit and refactor-safe.

Verify:
- Use derived queries for simple conditions.
- Use `@Query` or custom repositories for complex conditions.
- Use `@Param` and named parameters, not positional parameters like `?1`.
- Do not `findAll()` and then filter, sort, or page in Java.
- Use `existsBy...` for existence and `countBy...` for counts.

Bad:
```java
@Query("select o from Order o where o.status = ?1")
```

Good:
```java
@Query("select o from Order o where o.status = :status")
List<Order> findByStatus(@Param("status") OrderStatus status);
```

## Fetch

Goal: load required associations intentionally.

Verify:
- Fetch required associations with `join fetch`.
- Resolve N+1 risks with `join fetch`.
- Do not use `@EntityGraph`.
- Do not create fetch plans by iterating lazy associations.

Good:
```java
@Query("""
    select o from Order o
    join fetch o.lines
    where o.id = :id
""")
Optional<Order> findWithLinesById(@Param("id") OrderId id);
```

## Read And Pagination

Goal: default to entity loading and mapper-based read output.

Verify:
- Load entities first and map them with mappers.
- DTO/projection queries are only for summaries, aggregates, or native queries.
- Use managed entities inside command/update transactions.
- List queries use `Pageable`.
- Complex `@Query` + `Pageable` has an explicit `countQuery`.
- Java code does not paginate after loading all rows.

Bad:
```java
orderRepository.findAll().stream().skip(offset).limit(size).toList();
```

Good:
```java
Page<Order> findByStatus(OrderStatus status, Pageable pageable);
```

## State Change And Locking

Goal: change state through entities, not repository mutation queries.

Verify:
- State changes load an entity and call a domain method.
- Persistence uses JPA dirty checking.
- Avoid update/delete queries and bulk updates/deletes.
- Use `@Lock` when concurrency control is needed.
- Bulk queries are exceptional operation, batch, or mass-correction cases only.

Bad:
```java
@Modifying
@Query("update Order o set o.status = :status where o.id = :id")
void updateStatus(@Param("id") OrderId id, @Param("status") OrderStatus status);
```

Good:
```java
@Lock(LockModeType.PESSIMISTIC_WRITE)
@Query("select o from Order o where o.id = :id")
Optional<Order> findByIdForUpdate(@Param("id") OrderId id);
```

## Testing

Goal: prove changed queries against a real database behavior.

Verify:
- New or changed queries have repository tests.
- Spring Data JPA repositories are not mocked.
- Join fetch, pagination, and locking queries use real database tests.

## Final Check

- Repository methods express persistence/query intent only.
- Fetch, pagination, and lock behavior are test-covered when changed.
- Command use cases load managed entities and let domain methods change state.
