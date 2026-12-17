# Local developer build and run

## Establish the developer loop

Inspect docs, shell scripts, IDE run configs, wrapper, parent POM, module graph, generated source bindings and launch mode before proposing commands. Distinguish:
1. Edit → focused test.
2. Edit → build relevant module and dependencies.
3. Edit → runnable development application, verified readiness.
4. Full clean/verify/package used before handing changes to CI.

Examples (only if correct for the project's layout and lifecycle):
- `./mvnw test` for unit test phase; `./mvnw -pl :service -am test` for a module and required upstream reactor projects. A `-Dtest=...` selector may also apply to upstream projects; account for no-match behavior without masking genuine missing tests.
- `./mvnw verify` when configured Failsafe integration tests and verify-bound checks must run. Do not use `integration-test` alone when teardown/verification is bound to later phases.
- A full clean build is useful for baseline/release fidelity. Do not add `clean` to every warm incremental edit loop unless required by non-incremental generators or correctness.
- `spring-boot:run` can be appropriate for source-based local startup, but its forked lifecycle, test classpath, packaging, plugin flags and environment may differ from the artifact CI actually produces. Compare actual dev run mode, packaged artifact launch, and configured readiness independently.
- Do not default to `install` when the project's workflow only needs `verify`; confirm any downstream consumers of the local repository.

## Maven build work

- Examine modules and dependency graph, plugin invocation timing, repeated executions inherited from parents, redundant resource/annotation processing, test compilation and build-helper/code generators. Check that generated sources are up to date after source removal/renaming, schema changes and profile switches.
- Benchmark reactor `-T` at conservative fixed values, or core-based values with known effective CPU. Only helps modules that can run concurrently. Inspect warnings from non-thread-safe plugins and collisions in output/shared resources. Avoid using `-amd` as a magic incremental build flag: it selects dependent projects, not detected source edits.
- Distinguish incremental compilation from artifact-level cache. Avoid removing arbitrary goal executions, generated-source steps or dependency checks just because the previous run did not modify files. Confirm artifact semantics with clean builds.
- Consider Maven Daemon (`mvnd`) for a local opt-in if supported and installed/approved. It reduces repeated Maven JVM startup and warmup, not automatically caches test results or fixes slow application tests. Keep the ordinary wrapper as the compatibility path unless adopting a new tool is explicitly authorised. Do not assume CI has a persistent daemon.
- Evaluate dependency resolution/mirrors, SNAPSHOT update policies and local repository overhead from actual logs. Offline mode is only a diagnostic/local option when all required artifacts are present; do not impose it on CI or disable security/dependency freshness checks.
- Consider Apache Maven Build Cache Extension only after checking Maven version/support and reproducibility; see CI reference for correctness. An extension must actually be configured; a boolean flag alone does not install it.
- Inspect JDK 25 compatibility of annotation processors, compiler release, JaCoCo, Mockito/mock maker, Byte Buddy/ASM, code generators, shading and other bytecode tools. Keep `--release` and toolchains consistent across local/CI; do not apply blanket version upgrades or weaken encapsulation to hide failures.
- Profile Maven JVM versus forked JVMs before tuning heap/GC. Keep test forks separate from Maven's heap settings; avoid oversubscription and unsupported tuning flags. For Java 25, verify defaults and flags against the installed version.

## Application run

Measure build-to-run separately from application boot and readiness. Use the actual start command with a safe local profile and isolated dependencies. Do not start apps with production credentials or hit production endpoints. Prefer existing readiness mechanisms or a safe smoke check; a process launched or log line printed alone is insufficient if it cannot serve requests. Compare typical warmed service/container state and clean startup separately.

Inspect actual slow initialisers: bean construction, auto-configuration, connection pools, migrations, network calls, logging, container start, classpath scanning. Spring Boot startup instrumentation (`ApplicationStartup`, approved Actuator startup endpoint or JFR) may help; enable only locally and avoid leaking endpoints/config. Do not enable global lazy initialisation solely to move work (and failures) from startup into first request; measure useful readiness and first-use latency. Preserve production eager validation and packaging contracts unless explicitly changing them.

## Primary references

- Maven reactor: https://maven.apache.org/guides/mini/guide-multiple-modules.html
- Daemon: https://maven.apache.org/tools/mvnd.html
- Spring Boot 4 requirements: https://docs.spring.io/spring-boot/4.0/system-requirements.html
- Maven Build Cache: https://maven.apache.org/extensions/maven-build-cache-extension/
