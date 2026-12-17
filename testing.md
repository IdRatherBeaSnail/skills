# Test performance without losing fidelity

## Inventory and classify

Determine actual test engine/provider and versions (Spring Boot 4 projects may use JUnit 6/Jupiter; do not assume that all use JUnit 5). Inspect Surefire and Failsafe effective config, naming patterns, custom includes/excludes, executions, tags, profiles, integration test teardown/verification, reports and coverage merge. Inventory plain unit, slice, context-load integration, real-component integration, external-service, and end-to-end tests. Tests named *IT or *Test can be bound differently in a corporate parent. Detect duplicate execution across plugins/jobs as well as missed classes. Never move tests or change names/filters without proving they are still executed in the authoritative verification path.

## Spring TestContext

1. Enable DEBUG logging for `org.springframework.test.context.cache` in a temporary test diagnostic configuration. Capture cache size, hit/miss statistics and context loads per test JVM; identify which configurations fragment the cache.
2. A context key includes configuration classes and locations, active profiles, property sources, dynamic properties, context initialisers, parent and customisers (including bean overrides such as `@MockitoBean` and `@MockitoSpyBean`). Compare repeated contexts and actual startup cost. A new JVM does not share this in-memory cache.
3. Standardise equivalent test configuration only where semantics really match. Use reusable composed annotations or test configuration for equivalent test groups; avoid per-class unnecessary overrides and accidentally differing properties. Keep genuinely distinct profiles/configurations distinct.
4. Prefer plain JUnit/Mockito for isolated business logic and relevant auto-configured slices (e.g. MVC, JPA, JSON) for framework boundaries. Preserve real end-to-end/integration coverage of wiring, security, transactions, database constraints, serialization, messaging, etc. Do not replace meaningful integration behavior with mocks merely to make a test faster. Verify Boot 4 module dependencies and annotation import paths against the exact version.
5. Investigate `@DirtiesContext` and context invalidation. Replace with reliable state cleanup only if complete isolation is demonstrated; do not delete it blindly. If eviction is a measured problem, benchmark a bounded cache size adjustment (`spring.test.context.cache.maxSize`) against memory constraints. More cached contexts consume memory, connection pools and other services.

## Concurrency budget

Treat module concurrency (-T) × test forks (forkCount) × per-fork Jupiter workers as an approximate upper concurrency bound when each layer is active; add CI shard concurrency per machine and test/external service/container resource demands. Inspect actual CPU quota/affinity, process RSS and heap, not host core count. A multi-module reactor with 4 module threads and 4 forks per module could already launch 16 concurrent JVMs before JUnit threading.

- Start with existing configuration, measure one variable at a time. Compare a small number of reused forks with controlled intra-JVM parallelism. `reuseForks=true` normally reduces per-class JVM creation; `forkCount=1` per module often favours Spring context reuse, but benchmark. More forks split the cache, repeat startup and may create independent containers. Separate lightweight unit workload from resource-heavy integration workload only when lifecycle semantics remain intact.
- For JUnit Jupiter use version-appropriate `junit-platform.properties` or plugin system properties, not an assumption that Surefire's legacy `parallel`/threadCount controls Jupiter. The opt-in flag alone does not make tests concurrent. An illustrative conservative configuration for a verified parallel-safe unit suite is:
  ```properties
  junit.jupiter.execution.parallel.enabled=true
  junit.jupiter.execution.parallel.mode.default=same_thread
  junit.jupiter.execution.parallel.mode.classes.default=concurrent
  junit.jupiter.execution.parallel.config.strategy=fixed
  junit.jupiter.execution.parallel.config.fixed.parallelism=2
  ```
  Do not make this global across mixed tests unless they are demonstrably safe. Preserve sequential integration groups; use separate plugin executions/profiles/configuration or JUnit restrictions (e.g. @Execution, @ResourceLock, @Isolated) appropriate to the suite and versions. Avoid parallel Spring tests involving @DirtiesContext, @MockitoBean/@MockitoSpyBean, ordered test methods or mutations of shared state/services according to Spring guidance.
- Assess global mutable state, static singletons, time, random sources, ports, temp directories, shared schemas, messaging topics, mocks, system properties, external calls and resource locks. Use independent test data/resources, random ports and proper cleanup where semantics permit. Cross-JVM resources need cross-process isolation; a Java lock only protects one JVM.
- Avoid `forkCount=0` with Maven reactor parallelism; shared JVM properties and instrumentation can change behavior. JaCoCo agent setup and other JVM options may need forked execution. Preserve inherited `argLine`/late property expansion and inspect actual launched JVM arguments. Do not overwrite JaCoCo/Mockito agent options or merge coverage incorrectly.

## Testcontainers and integration dependencies

Measure image pull, container start/readiness, migration, fixture setup and per-test query/workload independently. Reuse an isolated container for a test group/suite only if lifecycle, property wiring and cleanup are correct, with reset of data, sequences, schemas, messages and other state where applicable. A singleton lifecycle across test classes must not be combined with extension-managed per-class stop behavior; verify dependency-specific guidance. Never let a cached Spring context refer to a stopped or differently addressed container. Reuse across separate local runs, if approved, is not the same as suite-level reuse; avoid experimental persistent reuse in CI or on shared runners without an explicit policy.

Use existing approved registries and pinned image versions, not unsafe substitution of an in-memory database for a production-compatible DB. Check Docker/Podman availability, memory, quotas, wait strategies, network access, and service fixture cleanup. Replace arbitrary sleeps with condition-based waits when equivalent; do not shorten timeouts or remove checks just to hide slow readiness.

## Coverage, flakiness and Java 25

Confirm JaCoCo officially supports Java 25 (0.8.14 was the first official support; verify actual project version and compatibility). Inspect relevant Mockito/Byte Buddy/ASM/instrumentation versions and explicit agent config; do not disable coverage or agent warnings blindly. Compare exact gates and reports with an equivalent full suite and artifact.

Run parallelism and shared-context changes repeatedly, including order-sensitive/resource-sensitive tests. Track failed/error/skipped/flaky outcomes and any reruns (retry-to-green is not proof of reliability). If failures arise, isolate affected tests and revert/tune the change instead of weakening assertions or hiding flakes. Check test identity and behavior, not just total count.

## Primary references

- Spring Framework context caching: https://docs.spring.io/spring-framework/reference/testing/testcontext-framework/ctx-management/caching.html
- Spring parallel test limitations: https://docs.spring.io/spring-framework/reference/testing/testcontext-framework/parallel-test-execution.html
- Spring Boot test slices: https://docs.spring.io/spring-boot/appendix/test-auto-configuration/slices.html
- Surefire forks: https://maven.apache.org/surefire/maven-surefire-plugin/examples/fork-options-and-parallel-execution.html
- JUnit parallel execution (select exact major/minor guide): https://docs.junit.org/current/user-guide/
- JaCoCo release history: https://www.jacoco.org/jacoco/trunk/doc/changes.html
- Testcontainers patterns: https://java.testcontainers.org/test_framework_integration/manual_lifecycle_control/
