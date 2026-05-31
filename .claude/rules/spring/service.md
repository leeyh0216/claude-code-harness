---
paths:
  - "src/main/java/**/*.java"
---

# Spring Service Rules

Apply to Spring services. Class names are flexible; choose sections by method responsibility.

## Section Router

- External IO, retry, compensation, or long workflow: **Orchestration Workflow**.
- Reusable DB state change: **Transactional Command**.
- Reused entity lookup, fetch plan, or lock inside an existing transaction: **Aggregate Access**.
- Short boundary use case from controller, scheduler, batch, or listener: **Application Use Case**.
- One feature may use multiple sections. Classify each method by transaction, IO, and entity boundary.

## Application Use Case

Goal: handle a short boundary use case and return an external-safe result.

Verify:
- Write methods define `@Transactional`.
- Public methods return DTOs, ids, primitives, or value objects; never JPA entities.
- Controller DTOs are allowed only when they expose no HTTP runtime types.
- Simple CRUD may call repositories directly.
- Reused entity lookup goes to **Aggregate Access**.
- Reused state change goes to **Transactional Command**.
- Do not create input ports or persistence ports by default.

Bad:
```java
@Transactional
public Order approve(ApproveOrderRequest request) {
    Order order = orderRepository.findById(request.orderId()).orElseThrow();
    order.approve();
    return order;
}
```

Good:
```java
@Transactional
public ApproveOrderResponse approve(ApproveOrderRequest request) {
    Order order = orderRepository.findById(request.orderId()).orElseThrow();
    order.approve();
    return orderMapper.toResponse(order);
}
```

## Transactional Command

Goal: perform one reusable, short local DB state change.

Verify:
- Method owns `@Transactional`.
- Inputs are ids, primitives, value objects, or command DTOs.
- Method does not accept or return managed JPA entities.
- Entity state changes use domain methods.
- Persistence uses JPA dirty checking.
- Use locks when concurrent state changes need ordering.
- No controller DTO mapping, external IO, update query, or bulk mutation.

Bad:
```java
@Transactional
public Order cancel(Order order) {
    order.cancel();
    return order;
}
```

Good:
```java
@Transactional
public CancelOrderResult cancel(CancelOrderCommand command) {
    Order order = orderRepository.findByIdForUpdate(command.orderId()).orElseThrow();
    order.cancel(command.reason());
    return new CancelOrderResult(order.id());
}
```

## Aggregate Access

Goal: provide reusable managed entity loading only for callers already in a transaction.

Verify:
- Use only for reused complex lookup, `join fetch`, lock, or multi-repository lookup.
- Method requires `@Transactional(propagation = Propagation.MANDATORY)`.
- Use `readOnly = true` only for shared read lookups.
- Managed entities return only to transactional callers.
- No controller, API response, event, or orchestration flow receives the entity.
- No state change, DTO mapping, external IO, or workflow logic.

Bad:
```java
@Transactional
public Order load(OrderId orderId) {
    return orderRepository.findById(orderId).orElseThrow();
}
```

Good:
```java
@Transactional(propagation = Propagation.MANDATORY)
public Order loadForChange(OrderId orderId) {
    return orderRepository.findWithLinesByIdForUpdate(orderId).orElseThrow();
}
```

## Orchestration Workflow

Goal: coordinate external work and long workflow without holding a DB transaction.

Verify:
- Orchestration methods are not transactional.
- Methods do not accept, return, store, or pass JPA entities.
- Methods do not call repositories or **Aggregate Access** directly.
- Steps exchange ids, primitives, value objects, command DTOs, or result DTOs.
- DB updates are delegated to **Transactional Command**.
- Retryable steps are idempotent or compensatable.
- Use ports for external APIs, messaging, storage, filesystem, vendor SDKs, and other services.
- One adapter may implement multiple small ports for the same external system.

Bad:
```java
@Transactional
public void sync(OrderId orderId) {
    Order order = orderRepository.findById(orderId).orElseThrow();
    DeliveryResult result = deliveryPort.request(order);
    order.markDeliveryRequested(result.requestId());
}
```

Good:
```java
public void sync(OrderId orderId) {
    DeliveryResult result = deliveryPort.request(orderId);
    orderCommand.markDeliveryRequested(orderId, result.requestId());
}
```

## Final Check

- Each method matches exactly one primary section.
- Do not weaken rules by mixing sections inside one method.
- If a rule must always run at edit/commit time, enforce it with a hook instead of this file.
