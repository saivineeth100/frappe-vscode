# Headless CI validation

[Documentation home](index.md) · [AI and MCP](ai.md) · [Developer validation reference](../developer-docs/diagnostics/validation.md)

**In this guide**

- [Validate your source in CI](#validate-your-source-in-ci)
- [Run validation with your settings](#run-validation-with-your-settings)
- [CI example — capture without masking the exit](#ci-example--capture-without-masking-the-exit)
- [Read the output and exit code](#read-the-output-and-exit-code)
- [Shared verification and parity](#shared-verification-and-parity)
- [Qualification and release limits](#qualification-and-release-limits)
- [Developer reference](#developer-reference)
- [Shared index and qualification](#shared-index-and-qualification)


## Validate your source in CI

Use headless validation in a CI job to check saved Frappe source without opening VS Code. It uses the same diagnostic rules and settings as the editor and MCP. It does not import or execute application code, run migrations or access a live site.

The CLI entry point is `python/validate_ci.py`; availability depends on the installed extension package and platform.

## Run validation with your settings

Run the CLI with the supported interpreter from the installed extension package. Supply both the workspace path and a JSON settings file. For example:

```bash
python validate_ci.py --workspace /fixture/A --settings /fixture/config.json
```

Replace the example paths with your CI workspace and settings file. Resolve the installed CLI and interpreter from the package manifest. Do not fall back to a source checkout or install dependencies during validation. Both flags are required; unknown/duplicate flags, invalid settings and missing required context fail closed.

`--help` alone exits 0 without starting the engine (not a scan). No implicit cwd, previous settings, inferred site or arbitrary code execution. The CLI uses the same diagnostic configuration, including mandatory syntax checks. The source index must be ready; metadata discovery alone is not sufficient.

This CLI emits NDJSON, not SARIF, so do not pass `--format sarif`.

## CI example — capture without masking the exit

Illustrative shell fragment using the example invocation; this is not a replacement for the independent consumer check. The output files must be approved job artifacts, never written to an arbitrary protected path. No automatic upload or release.

```bash
rc=0
python validate_ci.py --workspace /fixture/A --settings /fixture/config.json > validation.ndjson 2> validation.stderr || rc=$?
# Pass the captured stream, process code and independent eligible manifest
# to the qualified CI consumer; do not certify success from rc alone.
printf 'Validation process exit: %s\n' "$rc"
exit "$rc"
```

The shell fragment only preserves process status. A CI gate must additionally verify stream framing, required start/source/terminal records, matching digests, source currentness, independent eligible manifest, counts, omissions and exit consistency. Until the consumer is qualified, this fragment is not a release gate or certification of clean validation.

Do not write a second scanner or assume that an exit code 0 means all evidence was delivered.

## Read the output and exit code

Stdout is UTF-8 machine records, one complete JSON object per line. Stderr is fixed sanitized operational messages. No banners or tracebacks. The start identifies schema version 1 and scope/registry/policy digests. Source records contain sequence, authorized relative path and typed MCP-compatible projection using Unicode code-point ranges; protected failures omit path.

The terminal records run-level status and disjoint counts, omissions and exit_code. See the [developer CI reference](../developer-docs/ci-validation.md) for exact record fields. Records stream in captured deterministic order, not an all-source in-memory list. Whole-record cap and envelope overhead must be qualified; the candidate per-source projection cap is 64 KiB, not a new general transport or aggregate cap.

Missing required evidence means incomplete even if the underlying neutral analysis completed. A terminal appears exactly once after admitted workers drain; process kill or broken output may prevent terminal delivery.

No invented success when terminal missing.

| Process exit | Meaning for a scan |
|---:|---|
| 0 | Complete, at least one eligible source, all complete, zero surviving findings and no required omissions |
| 1 | Same completeness, at least one surviving finding of any severity |
| 2 | Invalid or incomplete, unsupported, stale, failed, unknown, missing evidence or zero eligible scope |
| 130 | Cooperatively handled operator interruption if platform permits; missing valid terminal is non-success regardless of process code |

Examples : a complete scan with one warning exits 1, not 0. A complete scan with all applicable findings suppressed exits 0 only if at least one eligible source and all required evidence remains. An empty or all-not-applicable scope exits 2.

Metadata-only, unsupported version, same-size source edit with changed digest before final acceptance, or required omitted evidence exits 2. A terminal reporting three eligible sources but only two records is rejected by the external consumer, even if exit 0. These are synthetic test oracles, not observed behavior.

## Shared verification and parity

Compare the same saved disk source, registry, policy, scope and qualified version. Standalone does not equal an unsaved LSP buffer. Compare canonical rules, branches, evidence, suppression, coverage, discriminators and source mappings against independent independent test oracles; equality of adapters alone is insufficient.

Normalize only representation differences such as UTF-16 LSP and Unicode code-point CI/MCP coordinates; never erase semantic differences or omission counts. CI has no diagnostic persistence write authority.

Use Engine and index storage existing index lifecycle and Validation service/Diagnostic registry and runner shared service, cache retention conditional retention and validation and cache contracts currentness.

No user-cache cleanup, unqualified parser fallback or new thresholds.

```mermaid
sequenceDiagram
    participant J as CI job
    participant C as CI adapter qualified CLI
    participant I as Engine and index storage coherent capture
    participant V as Validation service/Diagnostic registry and runner shared validation
    participant E as External independent consumer
    J->>C: Explicit authorized workspace and settings
    C->>I: Check source-ready scope and current capture
    I-->>C: Captured ordered authorized sources
    C-->>E: Start record with exact captured digests
    loop Bounded source partitions
        C->>V: Existing service with captured policy and source
        V-->>C: Typed neutral result and coverage
        C-->>E: Bounded whole source record
    end
    C->>C: Final currentness and coverage, drain actual workers
    C-->>E: One terminal if stream remains available
    C-->>J: Exit status
    E->>E: Independent eligible manifest, evidence, counts, digests and exit check
```

```mermaid
flowchart TD
    A[Captured source-ready scan] --> B{Valid stream, one terminal, matching counts and currentness?}
    B -->|No| X[External gate non-success]
    B -->|Yes| C{Complete and at least one eligible source?}
    C -->|No| D[Exit 2, or handled interrupt 130]
    C -->|Yes| F{Required evidence omitted?}
    F -->|Yes| G[Exit 2]
    F -->|No| H{Surviving findings?}
    H -->|Yes| I[Exit 1]
    H -->|No| J[Exit 0]
    D --> X
    G --> X
    I --> K[Complete scan with findings; not clean]
    J --> L[Clean only with independent evidence]
```

## Qualification and release limits

Use only qualified platform/interpreter combinations. Verify parser compatibility, output backpressure, resource bounds, cancellation and cleanup against the [release procedure](../developer-docs/release-procedure.md). An interrupted process, disk-full error or broken consumer pipe must not be treated as a successful scan or automatically replayed.

## Developer reference

See [CI protocol and verification examples](../developer-docs/ci-validation.md) for the complete machine-readable result contract and independent test oracles.

## Shared index and qualification

Headless validation uses the same authorized source index, rules and typed observations as editor validation; it does not run Bench effects or gain diagnostic-slot write authority. Incomplete indexing or unqualified runtime is an incomplete outcome, not a successful clean validation. The existing NDJSON and exit-code contract remains unchanged.
