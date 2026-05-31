---
paths:
  - "src/main/java/**/*Configuration.java"
  - "src/main/java/**/config/**/*.java"
  - "src/main/java/**/*Properties.java"
---

# Spring Configuration Rules

Apply to Spring `@Configuration`, `@Bean`, and `@ConfigurationProperties` classes.

## Properties

Goal: bind external configuration to validated typed objects.

Verify:
- Use `@ConfigurationProperties` even for a single property.
- Do not use `@Value`.
- Declare `@Validated` on properties classes.
- Required values use `@NotNull`, `@NotEmpty`, `@NotBlank`, or stricter constraints.
- Prefer immutable constructor-bound properties with records or final fields.
- Do not provide fake defaults for required values.

Bad:
```java
@Value("${payment.timeout}")
private Duration timeout;
```

Good:
```java
@Validated
@ConfigurationProperties("payment")
record PaymentProperties(
        @NotNull Duration timeout
) {
}
```

## Registration

Goal: make configuration binding explicit.

Verify:
- Register properties with `@EnableConfigurationProperties` on a `@Configuration` class.
- Do not use `@ComponentScan` from configuration classes.
- Keep each configuration class focused on one external system or infrastructure concern.

Bad:
```java
@Configuration
@ComponentScan("com.example.payment")
class PaymentConfiguration {
}
```

Good:
```java
@Configuration
@EnableConfigurationProperties(PaymentProperties.class)
class PaymentConfiguration {
}
```

## Conditional Branching

Goal: keep property-based bean choices explicit and isolated.

Verify:
- Split type/provider choices with inner `static @Configuration` classes.
- Use `@ConditionalOnProperty`, not inline `if` statements in `@Bean` methods.
- Use explicit `prefix`, `name`, and `havingValue`.
- Avoid `matchIfMissing = true` unless the default provider is intentional.

Bad:
```java
@Bean
PaymentClient paymentClient(PaymentProperties properties) {
    if ("mock".equals(properties.type())) {
        return new MockPaymentClient();
    }
    return new RealPaymentClient();
}
```

Good:
```java
@Configuration
@EnableConfigurationProperties(PaymentProperties.class)
class PaymentConfiguration {
    @Configuration
    @ConditionalOnProperty(prefix = "payment", name = "type", havingValue = "real")
    static class RealPaymentConfiguration {
        @Bean
        PaymentClient paymentClient(PaymentProperties properties) {
            return new RealPaymentClient(properties.timeout());
        }
    }
}
```

## Bean Methods

Goal: build infrastructure objects without hiding application behavior.

Verify:
- `@Bean` methods create and wire objects only.
- No business rules, workflows, remote calls, or database calls in `@Bean` methods.
- Do not log full properties objects; secrets may be bound there.

## Final Check

- No `@Value` remains.
- Required configuration fails at startup when missing or invalid.
- Property-based branches are separate configuration classes.
- Configuration code does not depend on component scanning side effects.
