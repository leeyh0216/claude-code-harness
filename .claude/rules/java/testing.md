---
paths:
  - "src/test/java/**/*.java"
---

# Java Testing Rules

## Test Structure

Goal: make each test explain one behavior.

Verify:
- Use JUnit 5.
- Use `@DisplayName` for behavior.
- Test methods are discoverable by JUnit with `@Test`, `@ParameterizedTest`, or another JUnit 5 test annotation.
- Use `// given`, `// when`, `// then`.
- Use `// when & then` only for exception assertions.
- Prefer `@ParameterizedTest` for one behavior with many inputs.
- Do not use Java `assert`; use JUnit/assertion-library assertions.

Bad:
```java
@Test
void test1() {
    Order order = OrderFixture.shipped();
    assertThatThrownBy(order::cancel).isInstanceOf(RuntimeException.class);
}
```

Good:
```java
@Test
@DisplayName("배송된 주문은 취소할 수 없다")
void cannotCancelShippedOrder() {
    // given
    Order order = OrderFixture.shipped();

    // when & then
    assertThatThrownBy(order::cancel)
        .isInstanceOf(OrderCannotBeCanceledException.class);
}
```

## Behavior Boundary

Goal: verify the behavior owned by the test target.

Verify:
- One test verifies one behavior.
- Assertions check observable results.
- Domain rules are tested directly in domain tests.
- Transitive tests are avoided unless the cross-layer contract is the behavior.

Bad:
```java
orderService.cancel(orderId);

assertThat(orderRepository.findById(orderId).orElseThrow().getStatus())
    .isEqualTo(OrderStatus.CANCELED);
```

Good:
```java
order.cancel();

assertThat(order.status()).isEqualTo(OrderStatus.CANCELED);
```

## Fixtures

Goal: keep test setup valid and visible.

Verify:
- Fixtures create valid default objects.
- Test-specific differences are visible at the call site.
- Hidden intent is split into a builder or named factory method.

Bad:
```java
Order order = OrderFixture.order();
```

Good:
```java
Order order = OrderFixture.order().shipped().build();
```

## Test Doubles

Goal: mock only boundaries owned by the test.

Verify:
- Do not mock domain objects or value objects.
- Do not mock Spring Data JPA repositories.
- Interfaces may be mocked when the test owns that boundary.
- Prefer MiniStack or Testcontainers for infrastructure.
- Mock infrastructure only when MiniStack/Testcontainers cannot cover the case.

Bad:
```java
when(orderRepository.findById(orderId)).thenReturn(Optional.of(order));
```

Good:
```java
Order order = OrderFixture.cancelable();
```

## Final Check

- The test name, setup, action, and assertion all describe the same behavior.
- The test does not prove another layer by accident.
- Infrastructure behavior is verified with realistic infrastructure when practical.
