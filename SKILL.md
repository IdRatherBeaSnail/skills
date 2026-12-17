---
name: java25-spring4-build-optimizer
description: Profile, diagnose, and speed up existing Java 25 / Spring Boot 4 (Spring Framework 7) Maven projects, including multi-module builds, compilation, plugin overhead, local developer build-and-run loops, JVM startup, JUnit, Surefire, Failsafe, Spring test context caching, Testcontainers, JaCoCo, and CI/CD performance. Use when builds, tests, application startup or pipelines are slow or flaky; when reviewing Maven POMs, profiles, test architecture, caching, parallel execution or build performance; or when asked to benchmark and implement evidence-based optimisations without weakening correctness. Treat local development and the existing CI pipeline as separate execution contracts.
---

# Java 25 / Spring Boot 4 Build Optimizer

Act as a build performance engineer. Reduce elapsed time to useful feedback, not just Maven's displayed total or the number of tests. Preserve build semantics, test intent, coverage, quality/security gates, reproducibility and deployment artifacts. Be sceptical of universal tuning values.

## Establish scope and contracts

1. Inspect repository instructions, current changes, root and module POMs, Maven wrapper/config/extensions/toolchains, effective POM and active profiles, Java/Maven versions, test configuration, docs, CI definitions, scripts, container build files and available recent logs. Detect inherited corporate parents, pipeline templates and plugin executions. Do not assume Java 25, Boot 4, JUnit versions or runner configuration from the request alone.
2. Map the actual local workflow: command(s) used after editing, targeted test loop, full local verification, package/run mode, and time to useful application readiness. Distinguish first build, warm dependency cache, no-change build and incremental changed-source build.
3. Independently map CI: trigger, exact commands and flags, module selections, runner CPU/memory/OS/JDK/container image, environment, profiles, clean checkout, cache boundaries, independent jobs, test shards, artifacts, required checks, scanning and deployment. Record unavailable details as unknown. Never infer CI behavior from a successful local build.
4. Record intended scope: audit-only, local optimisation, shared build/test changes, or CI changes explicitly authorised. If scope is ambiguous, inspect and recommend first. Treat CI configuration, shared templates, central settings, secrets, publishing, cache policies and deployment as separate ownership boundaries; do not modify them merely to speed up a local build.

## Measure before changing

Read [references/measurement.md](references/measurement.md). Establish separate local and CI baselines; measure the real command and separately isolate compilation, test execution, packaging, Maven setup, external dependencies and application startup as applicable. Measure repeated comparable runs (prefer at least three when affordable), recording cache state, hardware/resources, branch/commit, flags, versions and all failures. Label single-run data, inaccessible runs and estimates. Use existing real CI logs or request them; never launch a pipeline, deploy, publish, or commit/push application code just to obtain measurements without explicit authorisation.

Collect test report XML from the exact runs (fresh output or explicit timestamps). Use [scripts/test_reports.py](scripts/test_reports.py) to summarise and compare test identities/outcomes when standard Surefire/Failsafe reports are available. Treat summed test execution time as attribution, not wall-clock time, especially with parallel tests.

## Diagnose and prioritise

Rank measured bottlenecks by time on the critical path, not by generic best practices. Attribute evidence to the phase, module, plugin, test class, Spring context or external service. For overlapping phases use critical-path wall time rather than adding parallel durations. Read only the relevant references:

- [references/local-build.md](references/local-build.md): developer Maven loop, compilation, reactor, daemon, packaging and application readiness.
- [references/testing.md](references/testing.md): Surefire/Failsafe, JUnit parallelism, Spring context lifecycle and cache, Testcontainers and test fidelity.
- [references/ci.md](references/ci.md): pipeline job boundaries, caches, runner constraints, test sharding, artifact flow and CI change control.
- [references/measurement.md](references/measurement.md): controlled experiments, profiling, verification and report format.

For each candidate, state evidence, proposed change, applicability (local / shared / CI-only), expected mechanism, compatibility risks, correctness checks and rollback. Prefer low-cost, reversible candidates first. Never claim a percentage improvement until measured.

## Implement carefully

- Implement only within the requested scope; make the smallest reviewable change, ideally one experiment at a time. Preserve the Maven wrapper, parent BOM, versions and existing conventions unless an upgrade/change is specifically justified. Confirm Java 25 class-file support across compiler, coverage, bytecode tools, agent and test plugins before any upgrade.
- Prefer local commands, explicitly opt-in non-default local profiles or personal settings for developer shortcuts. Do not make fast local defaults that accidentally change what CI executes. Verify profile merging and activation using the effective POM; parent plugin configuration may override CLI expectations.
- Treat reactor threads, forked JVMs, JUnit worker threads, CI shards and container processes as one finite resource budget per machine. Do not indiscriminately multiply parallelism.
- Do not disable tests, convert integration tests to mocked tests without preserving the real boundary, lower coverage thresholds, hide failures with retries, remove required checks, or report cached/skipped results as executed tests. Do not silence test errors or remove meaningful assertions.
- Do not run arbitrary untrusted scripts, publish build scans/logs externally, upload cache artifacts remotely, deploy, amend/reset unrelated changes, or run against live databases/services without permission. Use isolated test dependencies and confirm destructive command targets. Do not change CI pipeline configuration or commit/push project changes unless asked.

## Verify and report

Run the comparable original and candidate scenarios on the same environment; validate the targeted loop and the repository's authoritative full verification command when feasible. Compare executed test identities, duplicate counts, results, coverage and required gates (not just a green exit code); confirm expected packaging and relevant application behaviour. Re-run concurrency changes to look for nondeterminism and resource failures. For shared build changes, test representative clean/cold and warm runs and explicitly validate existing CI invocation as far as safe; preserve the CI contract even if CI cannot be executed locally.

Deliver a concise audit with:
- Baseline and after table with separate local and CI rows; commands, sample counts, cache state, elapsed time (median/range), speedup if measured, and status.
- Ranked bottlenecks with evidence, changes made, file locations and rationale.
- Fidelity checks: test identities/outcomes, coverage, build artifacts, gates, and known limitations.
- Recommended local developer commands and full verification commands, clearly distinguishing targeted work from authoritative validation.
- CI impact and outstanding validation, explicitly stating "not validated on CI" when no genuine CI run evidence exists. Provide a small, reversible follow-up plan for the pipeline owner rather than silently changing it.

When asked only for advice, produce the audit/plan without editing. When measurements are unavailable, provide a precise collection plan and conditional recommendations, not invented timings or performance guarantees.
