---
paths:
  - "src/main/java/**/client/**/*.java"
  - "src/main/java/**/adapter/**/*.java"
  - "src/main/java/**/infra/**/*.java"
  - "src/main/java/**/*Client.java"
  - "src/main/java/**/*Adapter.java"
---

# Spring Client Rules

Apply to outbound clients, external adapters, vendor SDK wrappers, and HTTP clients.

## Boundary

Goal: isolate external systems behind explicit ports/adapters.

Verify:
- Application/service code depends on a port interface for external systems.
- Adapter implementation owns the vendor SDK, HTTP client, and protocol details.
- Do not create ports for internal Spring services only to mock them.
- One adapter may implement multiple small ports for the same external system.
- Domain objects are not used as external request/response DTOs.

Bad:
```java
class OrderService {
    private final RestClient restClient;
}
```

Good:
```java
interface DeliveryPort {
    DeliveryResult requestDelivery(DeliveryCommand command);
}
```

## Construction

Goal: configure clients once and inject them.

Verify:
- SDK/HTTP clients are created in configuration, not inside business methods.
- Base URL, credentials, timeout, retry, and provider type come from `@ConfigurationProperties`.
- Do not log credentials, tokens, headers, or signed URLs.
- Prefer Spring `RestClient`, `WebClient`, or HTTP service interfaces over ad hoc HTTP code.

Bad:
```java
RestClient client = RestClient.create("https://delivery.example.com");
```

Good:
```java
@Bean
RestClient deliveryRestClient(RestClient.Builder builder, DeliveryProperties properties) {
    return builder.baseUrl(properties.baseUrl().toString()).build();
}
```

## Resilience

Goal: fail predictably when dependencies are slow or unavailable.

Verify:
- Every network client has explicit connect/read/request timeout settings.
- Retries are bounded and use backoff.
- Retry only transient failures such as timeout, I/O, or selected 5xx responses.
- Do not retry validation, authorization, not-found, or business failures.
- Circuit breaker/bulkhead/time limiter is considered for high-traffic or fragile dependencies.

Bad:
```java
return deliveryClient.request(command);
```

Good:
```java
return deliveryRetry.executeSupplier(() -> deliveryClient.request(command));
```

## Error Translation

Goal: convert external failures into application-owned failures.

Verify:
- Adapter translates vendor/HTTP exceptions into application exceptions or result types.
- Preserve the original cause.
- Do not leak vendor exception types across the port boundary.
- Include safe identifiers for troubleshooting, not raw payloads or secrets.

Bad:
```java
throw new RuntimeException(e.getMessage());
```

Good:
```java
throw new DeliveryRequestFailedException(orderId, e);
```

## Testing

Goal: test adapter behavior at the boundary.

Verify:
- Unit tests may fake the port when testing callers.
- Adapter tests use realistic protocol tests when practical.
- Prefer MiniStack for AWS and Testcontainers or test servers for other infrastructure.
- Mock vendor SDKs only when realistic infrastructure cannot cover the case.

## Final Check

- Business code does not instantiate or configure external clients.
- Each external call has timeout and failure translation.
- Sensitive external payloads cannot appear in logs.
- Port shape is client-owned and not copied from vendor SDK types.
