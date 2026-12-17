# Measuring build and test performance

## Scenario matrix

Use the project's actual wrapper (`./mvnw` on Unix, `mvnw.cmd` on Windows) and commands as the starting point. Examples are hypotheses, not defaults.

| Environment | Scenario | Question |
|---|---|---|
| Local | First clean verification, existing dependency cache | Cost of a full rebuild without already compiled classes |
| Local | Warm unchanged build, no clean | Repeated incremental iteration cost |
| Local | Real representative edit (source/test), same warm state per run | Feedback after a change, not a no-op |
| Local | Focused test command in correct module/dependency context | Time to confidence in a narrow change |
| Local | Package/build and start, or run from source using established mode | Time until usable and relevant smoke check passes |
| CI | Actual clean-checkout build job, dependency cache miss/hit separately | Build work on the runner, incl. setup |
| CI | Test jobs/shards, artifact and gate jobs | Critical path and bottleneck distribution |
| CI | Whole comparable pipeline run | Queue separately from execution and stage/job overlap |

Do not delete the developer's global repository or shared caches to simulate cold runs. Use isolated temporary cache dirs or comparable CI runs if approved and affordable. Separate dependency cache from compiled output cache, JIT state, Docker image cache and service startup state. Treat network volatility separately. Keep source changes and workload equivalent; randomise/interleave runs if practical. If a full run is costly, start with logs and targeted profiling, then ask before an expensive repeated suite.

Record: repo revision/diff, precise commands and flags, versions (Java vendor/25 patch, Maven, Boot, Surefire/Failsafe, JUnit provider, JaCoCo), CPU limit, RAM, heap, OS/filesystem, container constraints, cache state, elapsed wall time, exit code, per-phase/module timing, slow test classes, context counts, tests passed/failed/skipped, artifacts, coverage and GC/resource symptoms.

## Collect evidence

- Time the complete invocation externally (POSIX `time` or PowerShell `Measure-Command` with exit status captured). Preserve logs, stdout/stderr and timestamps; ensure logs do not expose credentials. Include process launches and wrapper setup; a Maven summary alone can omit work.
- Inspect resolved `help:effective-pom` (write evidence to a safe/temp path), `help:active-profiles`, wrapper and logs. Avoid printing/exporting effective settings, environment variables, authentication tokens or repository credentials.
- Use a locally approved Maven timing extension (Maven build-time profiler, OpenTelemetry extension or approved internal tooling) for phase/mojo/critical-path evidence if ordinary logs are insufficient. Do not add an extension/version without checking compatibility and policy; do not transmit build scans to third parties.
- Compare normal build phases with targeted diagnostic commands such as `compile`, `test-compile`, `test`, and `verify`, respecting reactor dependencies and custom bindings. A diagnostic skipped-test command is not a replacement for the authoritative build. Do not infer component durations by subtracting non-equivalent runs.
- For JDK 25 identify CPU saturation, RSS across Maven plus test JVMs, container memory quota and GC pauses. If justified, collect a brief local JFR on the actual expensive JVM (Maven vs test fork vs application) or GC log, using approved paths. Profiles can expose source paths, class names, SQL or data; keep them local, remove after review when appropriate. Do not assume a general JVM tuning flag helps.
- Collect Surefire/Failsafe XML after each run before the next run overwrites reports. Use the supplied script: `python3 <skill>/scripts/test_reports.py snapshot /path/to/repo --since <run-start-epoch-seconds> --out /safe/path/baseline.json`. Repeat for candidate and compare using `python3 <skill>/scripts/test_reports.py compare baseline.json candidate.json`. Omit --since only if reports are known fresh. For custom report directories pass repeated `--report-dir` options. An empty snapshot is invalid. Additional provider-specific or CI test reports may need separate inspection; identity comparison is not proof of assertion equivalence or coverage.
- Identify Spring context loads, cache hit/miss counts and evictions, Testcontainers startup time, DB migration/setup, broker waits, network calls, sleeps/timeouts and repeated resource initialisation. Correlate with wall time; XML testcase duration may exclude setup or may overlap concurrent tests.

## Acceptance criteria and reporting

Report median plus min/max (and number of samples); optional p90 only for sufficient observations. Speedup = baseline median / candidate median; savings = (baseline - candidate) / baseline × 100%. Compare like for like. Separate measured vs hypothesised vs not tested. Show regressions too. Do not claim a full-suite speedup from running fewer tests. Inspect changed test definitions, JaCoCo reports and meaningful coverage, required artifact contents and pipeline gates. A faster result that loses coverage, changes artifact semantics, creates stale cache reuse or introduces failures is a regression. If no actual CI run/log exists, explicitly mark CI results unvalidated.

## Primary references

- Maven extensions/profilers: https://maven.apache.org/extensions/
- JDK 25 diagnostic tooling: https://docs.oracle.com/en/java/javase/25/docs/specs/man/jcmd.html
