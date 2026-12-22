# Native Testing, debugging and structured logs

[Documentation home](index.md) · [Bench and sites](bench-and-sites.md) · [Explorer and Inspector](explorer-and-doctype-inspector.md) · [Developer contracts](../developer-docs/testing-debugging-and-logs.md)

**In this guide**

- [Before running or debugging](#before-running-or-debugging)
- [Discover tests in the native Testing view](#discover-tests-in-the-native-testing-view)
- [Reveal the tests relevant to your editor](#reveal-the-tests-relevant-to-your-editor)
- [Run a selected scope](#run-a-selected-scope)
- [Interpret inline results and output](#interpret-inline-results-and-output)
- [One-click application debugging](#one-click-application-debugging)
- [Stream structured logs](#stream-structured-logs)
- [Limits and troubleshooting](#limits-and-troubleshooting)


## Before running or debugging

Before running a test, select your workspace, host, Bench and a disposable test site (or a separately verified isolated environment). Make sure the runner or debugger is supported there. Production sites and sites whose isolation is unknown are not eligible. Trusting a workspace does not itself authorize a test run or debug attachment.

Opening source, the Test Explorer, the Inspector, a configuration preview or logs does not run code, install dependencies, change site settings or restart a process. Actual command flags and debugger recipes depend on qualification; this guide intentionally does not prescribe unverified Bench flags or a portable launch recipe.

## Discover tests in the native Testing view

Open VS Code’s Testing view. Tests are grouped by workspace/app, module, file, class and method. Parameterized instances appear only when the runner can enumerate them. The Inspector's Tests tab shows the same identity and status, not a second runner. The tree organizes tests by verified source associations.

A matching file name does not establish a DocType association. Static discovery does not import or execute the module. Inherited cases, helper methods and dynamic declarations are separate observations; an unproven test is not advertised as runnable. A qualified runtime enumeration, where needed, is an explicit isolated runner operation rather than automatic discovery.

For example, a test module contains two classes with a method called `test_ok`, a failing method, a skipped method and a parameter candidate. Their leaf identities are distinct:

```python
import unittest
class BaseHelper:
    def test_shared(self): pass
class A(BaseHelper, unittest.TestCase):
    def test_ok(self): self.assertTrue(True)
    def test_fail(self): self.assertTrue(False)
    @unittest.skip("fixture skip")
    def test_skip(self): pass
    def test_param(self): pass
class B(unittest.TestCase):
    def test_ok(self): self.assertTrue(False)
```

The static test inventory includes `A.test_ok`, `A.test_fail`, `A.test_skip`, `A.test_param` and `B.test_ok`. In this example, verified runner enumeration would additionally reveal `A.test_shared` and the two parameter instances `A.test_param[p0]` and `A.test_param[p1]`; this code does not itself demonstrate parameterized unittest support. A comment or `helper()` is not a discovered test.

When a test is deleted or renamed, stale runnable entries must be retired. The observed existing 250-file per-app discovery cap is not proof that discovery is complete; the native view must indicate incomplete coverage or support continuation without silently omitting eligible tests. Custom apps may receive priority without excluding eligible core tests.

## Reveal the tests relevant to your editor

Open a known test declaration or a controller with a proven test association. The native tree reveals the relevant ancestors, preferring exact method, then class/file. It does not steal editor focus, change site, run tests or expand unrelated nodes. Explicit collapse is respected until explicit reveal or genuinely changed context.

If two modules claim the same DocType, select the intended association; no unique association is guessed. Untitled, unsafe, stale or ambiguous sources do not trigger a guessed reveal. Exact native reveal behavior requires host qualification.

## Run a selected scope

1. Select the intended app, module, DocType, class, method or qualified parameter instance in the native Testing surface. Use exclusions where relevant. Overlapping selections are deduplicated.
2. Review the captured site, runner profile, current source and selection. A qualified selector must represent the exact selected leaf set. If it cannot, the action is unavailable or rejected rather than expanded to the whole module.
3. Explicitly authorize the run in the qualified isolated target. Use Run, Debug or Rerun Failed where supported. Rerun failed re-resolves only previously proven failed leaves against current source and capability.
4. Inspect actual attributable results. Cancel requests termination of the owned verified process tree; not-yet-started tests are not marked passed. A remote interruption or partial run may leave outcomes unknown. No automatic retry or cleanup of user data.

For example, selecting `A.test_ok` and `A.test_fail` excludes `B.test_ok` and `A.test_skip`. A runner that supports method-level selection can express exactly those leaves. A module-only adapter must reject the subset, not run all of `test_invoice.py`. Selecting one `p0` instance cannot run `p1` unless that was also explicitly selected.

The runner must support and execute exactly the selected tests.

## Interpret inline results and output

The status beside each test belongs to that particular run, site, source revision, class and parameter instance. It separates queued, started, passed, failed/error, skipped with observed reason, canceled/not-run, unknown/incomplete and historical stale outcomes. A successful process exit alone cannot mark every selected leaf passed. A truncated report cannot supply missing events.

Duplicate events are idempotent; contradictory terminal evidence remains ambiguous rather than overwritten. Coverage requires actual runner-supplied qualified coverage data; unavailable is different from zero.

For example, run R1 on `test-a.example.test`, revision r1, yields:

| Leaf | Observed result |
|---|---|
| `A.test_ok` | Passed |
| `B.test_ok` | Failed |
| `A.test_skip` | Skipped, fixture skip |

Results from an earlier run must not overwrite a newer run or an edited file. They may appear as history, clearly marked as belonging to the earlier run. Output is bounded and redacted, and a source link opens only a verified current path/range.

## One-click application debugging

Choose an eligible web, worker or test debug target; active-method/patch debugging depends on qualified supported recipes. The selected remote interpreter, debugpy, adapter, site, exact command arguments, transport, port and source mapping must be established first. The extension's own language-server debugging is separate.

Do not install debugpy implicitly, use a desktop interpreter fallback, activate a scheduler or restart a worker just to create a debug configuration.

Review the target and start a temporary debug configuration where supported. To save a persistent configuration, preview and confirm the changes separately. Existing `launch.json` entries are preserved; conflicts or stale files prevent the write. Canceling preview leaves `launch.json` unchanged. Debugging tests carries the exact native test selection and exclusions unchanged.

Prefer qualified private/local transport or an authorized remote tunnel; an open port is not a verified adapter. An occupied port requires rejection or an explicitly renewed choice, never killing an unrelated process.

For example, if your launch configuration contains a `User existing` entry, it remains untouched by a temporary session. A successful launch is not an attachment until the actual target's adapter handshake is verified. A qualified mapping from `/srv/alpha/apps/sales` to `/workspace/alpha/bench/apps/sales` can map `invoice.py:12` only in the authorized remote-A context and current revision.

A wrong host, stale source or unsafe path mapping prevents navigation.

Use **Stop** for a process tree owned by the extension, or **Detach** for a supported externally owned process. Detach must not terminate it. Cancellation while launching rejects late handshakes; remote loss may leave the operation indeterminate until independent reconciliation. Do not infer test success from attach or exit. The extension keeps tracking a process or tunnel until it has actually ended.

## Stream structured logs

Choose the authorized log source and the site (or the labelled Bench-wide scope) in the log view. Use native output/detail views to filter process/worker, observed severity and static asset noise. Filtering does not alter the underlying byte cursor or acquire more streams. Unknown site attribution or severity stays unknown. A Bench-wide stream cannot silently be labelled as site-specific.

For example, `web-A` emits an INFO request and an INFO static asset; `worker-A` emits an ERROR job. A static-asset filter hides the asset presentation, not the source record. A worker/error filter can show `job failed` while keeping cursor and provenance intact.

If the log rotates, is truncated or loses bytes, the view marks the discontinuity instead of silently joining unrelated records.

The initial tail is bounded to 64 KiB and may omit earlier history. Incomplete or malformed lines are marked incomplete or omitted; log text is not joined across different files. The view retains at most 1 MiB of redacted log data per stream, with up to four active streams per host.

Pause does not create an unbounded backlog; skip-to-tail is explicit and gap-aware. Secret-bearing fields/SQL parameters are redacted before retention; unsafe frames without qualified redaction are omitted. Hostile HTML or control content is inert. A source link must resolve to authorized exact source.

### Optional request/worker correlation

Explicitly opt in for a captured request or worker operation. A correlation identity must match host, site, epoch and qualified request identity, not merely a timestamp. A request R1/c1 on remote-A/epoch 1 can carry bounded redacted timing (synthetic 12 ms) and SQL operation metadata, not raw SQL parameters.

R2 at the same time or c1 on another site/epoch is not the same request. Missing completion is partial. Recording off, denied or unavailable does not start recording automatically; native Recorder is a separate qualified navigation route, not a duplicate profiling dashboard or automatic AI export.

## Limits and troubleshooting

Four owned groups per host, one test/debug group per site by default, and the existing output-size, privacy and cleanup limits still apply. These are target ceilings, not benchmark measurements. Log streaming has separate retention limits from ordinary command output.

Closing a log view releases its own watcher/timer/file/decoder/subscriber resources, not the Bench or an external process. If a runner, mapping, log format or capability cannot be established, retain unavailable/unknown status and inspect the selected context rather than bypassing safety or expanding execution. See the [developer guide](../developer-docs/testing-debugging-and-logs.md) for process, decoder and resource details.
