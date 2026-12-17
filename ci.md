# Existing CI/CD pipeline: separate execution contract

## Discovery before recommendations

Treat the pipeline as a separate consumer of Maven POMs and application artifacts. Inspect actual committed pipeline files (Jenkinsfile, GitHub Actions, GitLab, Azure, shared scripts or equivalent), existing approved job logs and documented requirements. Expand inherited templates only if accessible; otherwise flag the missing contract. Record for each stage/job:

- Exact shell, Maven command/goals, flags, selected project/profile, inherited configuration, working directory, wrapper, JDK, images and credentials mechanism (never print secrets).
- Runner type, CPU/memory quota, fresh workspace, caches, Docker capabilities, corporate proxy/registry, service containers, network latency, queue and job concurrency.
- Ordering and dependencies: checkout, setup, compile, unit tests, integration tests, packaging, artifact transfer, coverage/merge, lint/security/quality gates, publish/deploy; not all jobs use the same checkout or filesystem.
- Required test identity selection/shards, result upload, artifact and provenance contract, branch/protected checks, cache permissions, deployment gates.
- Evidence: stage durations, repeated dependency or image downloads, cache hit/miss, slowest shards, retry/failure reasons, idle time, critical path.

Do not assume the pipeline calls `mvn clean verify`, runs all tests in one JVM, shares compiled classes between jobs, or has the same activated profiles as the laptop. CI may build from the same commit using externally controlled templates. A local profile or command that works on a laptop is not proof of pipeline compatibility.

## Separation and change governance

Default to the existing CI commands and policies. For a local-only improvement, prefer separate developer commands or explicit opt-in local profiles not activated on CI (avoid activeByDefault, environment guessing and hidden ~/.m2 dependencies). Check flags and effective POM for existing CI invocation; even shared POM/test changes made for local benefit may change CI semantics. If actual command/template is unknown, mark compatibility unverified and request only necessary logs/configuration. Do not modify pipeline definitions, inherited central steps, deploy/release gates or runner resources without explicit CI-edit scope. Do not trigger pipeline runs or push application commits without authorisation. Propose patch and rollback to the pipeline owner when access/scope is limited.

## CI tuning hypotheses

- Use actual job critical path, not sum of all parallel job times. Distinguish queue delay from agent execution. Assess runner capacity/cost as well as seconds saved. A faster isolated Maven job may not shorten a pipeline waiting on a different gate.
- Inspect dependency cache restore/save times and hit rate. Cache Maven dependencies only under approved keys/policies (JDK/platform, Maven config, relevant dependency descriptors and repository policy). Cache restore can be slower than fetching already-local dependencies. Preserve repository/SNAPSHOT policy, avoid caching secrets, never trust writable caches populated by untrusted branches.
- Distinguish dependency cache (~/.m2/repository) from build-output cache and ephemeral output/artifacts. Do not blindly cache target directories or reuse stale generated classes, old reports, test results or coverage. Prefer explicit reproducible artifacts between stages when the existing pipeline contract expects them.
- Apache Maven Build Cache Extension (check >= Maven 3.9 and exact extension version) can reuse cacheable module outputs, but validate all relevant inputs: sources, POM/profiles, toolchain, generators, resources, test flags, plugin executions and external inputs. Check executionControl reconciliation and always-run requirements. A build run with tests skipped must never masquerade as a passing full verification. Required tests, integration checks, coverage and non-deterministic/external dependencies must execute when mandated. For an approved cache trial, compare forced uncached vs cache hit/miss with a real source/test edit, profile/flag change and clean verification. Never enable remote writes or distribute sensitive artifacts without permission and documented cache isolation.
- Avoid redundant compile/package across jobs only where consuming the same approved immutable artifact is semantically correct. Preserve existing job separation if it provides required isolation, reliability, coverage or security evidence.
- Tune module/fork/JUnit concurrency to the CI job's actual CPU/memory limits, service dependencies and co-located jobs. A laptop with more CPU or RAM can tolerate settings that fail in CI. Use measured constraints; no blanket `-T 1C` plus `forkCount=1C`.
- Shard broadly parallel-safe tests by historical duration and independent resources rather than simple equal test counts. Verify the union/multiset of stable identities across all shards, detect duplicate/omitted tests, preserve integration lifecycle and aggregate coverage and reports correctly. Do not introduce predictive or changed-only test selection as the sole validation for a required full suite.
- Retain existing quality gates, security scans, reporting, artifact versions and provenance. Compare cache-miss and warm runs, avoid hiding failures, preserve full clean noncached validation where required. Never trade green pipelines for lower test fidelity.

## Decision and validation template

| Proposed change | Local behavior | Existing CI behavior | Evidence | Required validation / owner | Rollback |
|---|---|---|---|---|---|
| Exact command/config diff | Describe | Unchanged / impacted / unknown | Logs/timings | Test the actual pipeline command and required gates, owner review | Revert exact change |

After an authorised CI experiment, compare matching pipeline runs on the same runner class/config and equivalent source/workload, cache state, available resources, gates and test results. If no real CI run is available, report local results and "CI not validated"; provide commands and checks for the owner. Do not conflate emulation with a genuine CI run.

## Primary references

- Maven cache extension concepts: https://maven.apache.org/extensions/maven-build-cache-extension/concepts.html
- Cache execution and reconciliation: https://maven.apache.org/extensions/maven-build-cache-extension/how-to.html
- Maven parallel test/fork behavior: https://maven.apache.org/surefire/maven-failsafe-plugin/examples/fork-options-and-parallel-execution.html
