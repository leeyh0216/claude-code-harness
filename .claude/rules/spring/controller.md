---
paths:
  - "src/main/java/**/*Controller.java"
  - "src/main/java/**/controller/**/*.java"
---

# Spring Controller Rules

Apply to `@Controller`, `@RestController`, and controller advice classes.

## HTTP Boundary

Goal: keep HTTP concerns at the edge.

Verify:
- Controllers call application services, not repositories.
- Controllers contain no service logic, domain rules, transactions, or workflow logic.
- HTTP runtime types stay in controllers/advice, not services.
- Controllers do not expose JPA entities in request or response bodies.

Bad:
```java
@PostMapping("/{id}/cancel")
public Order cancel(@PathVariable OrderId id) {
    Order order = orderRepository.findById(id).orElseThrow();
    order.cancel();
    return order;
}
```

Good:
```java
@PostMapping("/{id}/cancel")
public CancelOrderResponse cancel(@PathVariable OrderId id) {
    return orderService.cancel(new CancelOrderRequest(id));
}
```

## Request Validation

Goal: reject invalid HTTP input before it reaches application logic.

Verify:
- Use `@Validated` on controllers when validating method parameters.
- Request bodies use request DTOs with `@Valid`.
- Request DTO required fields use `@NotNull` or stricter constraints.
- Query/path parameters use explicit constraints such as `@Pattern`, `@Min`, and `@Max`.
- Request boolean fields use `Boolean`, not primitive `boolean`, to avoid implicit `false`.
- Validation checks shape, required fields, ranges, and formats.
- Business existence and state rules stay in domain/application logic.

Bad:
```java
public CreateOrderResponse create(
        @PathVariable String orderNo,
        @RequestBody CreateOrderRequest request
) {
    return orderService.create(request);
}
```

Good:
```java
@Validated
@RestController
class OrderController {
    public CreateOrderResponse create(
            @Pattern(regexp = "\\d{12}") @PathVariable String orderNo,
            @Valid @RequestBody CreateOrderRequest request
    ) {
        return orderService.create(request);
    }
}

record CreateOrderRequest(
        @NotNull Money amount,
        Boolean gift
) {
}
```

## Response Mapping

Goal: return explicit HTTP status and external-safe response DTOs.

Verify:
- Use response DTOs, ids, or empty responses; never entities.
- Use meaningful HTTP status: `201` for created resources, `204` for successful empty responses.
- Do not always return `200` for failures.
- Do not leak internal exception names, stack traces, SQL, or infrastructure details.

Bad:
```java
return ResponseEntity.ok(order);
```

Good:
```java
return ResponseEntity.status(HttpStatus.CREATED).body(response);
```

## Error Handling

Goal: centralize HTTP error translation.

Verify:
- Use `@RestControllerAdvice` for common exception-to-response mapping.
- Use RFC 9457 `ProblemDetail` for error responses.
- Per-endpoint `try/catch` is not used for normal domain/application exceptions.
- Error responses contain safe codes/messages only.

Bad:
```java
try {
    return orderService.create(request);
} catch (Exception e) {
    return ResponseEntity.internalServerError().body(e.getMessage());
}
```

Good:
```java
@ExceptionHandler(OrderCannotBeCanceledException.class)
ProblemDetail handle(OrderCannotBeCanceledException e) {
    ProblemDetail problem = ProblemDetail.forStatus(HttpStatus.CONFLICT);
    problem.setTitle("ORDER_CANNOT_BE_CANCELED");
    problem.setDetail(e.clientMessage());
    return problem;
}
```

## Final Check

- Controller methods only map HTTP input/output and delegate.
- Validation is declarative at the boundary.
- Business decisions are not implemented in the controller.
- Error responses use RFC 9457 and are stable and safe for clients.
