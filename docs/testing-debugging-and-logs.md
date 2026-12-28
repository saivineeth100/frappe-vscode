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

Open VS Code's **Testing** view (`workbench.view.testing.focus`) or use the Testing shortcuts in the **Frappe Quick Menu**. Tests are discovered statically across all indexed apps without importing or executing workspace Python code:

- **Static class & method detection:** Discovers `FrappeTestCase`, `IntegrationTestCase`, `UnitTestCase`, `unittest.TestCase`, custom `*TestCase` / `*TestSuite` / `BaseTest*` bases (such as `ERPNextTestSuite` and `BaseTestCommands`), transitive same-file subclasses, multi-line class headers, `async def test_*` methods, and `@parameterized.expand` literal cases (mapped to their exact runtime method names, e.g. `test_values_0_zero`).
- **Two tree layouts (toolbar toggle):** By default, tests are grouped as **App → Module → File → Class → Method → Case** (mapping `modules.txt` and DocType JSON `"module"` metadata to Frappe `Module Def` names). Click the **Show Flat File List / Group by Module** toggle icon in the Testing view title bar to switch between grouped modules and a flat **App → File** list. Every level is directly runnable and debuggable.
- **Refresh & live updates:** Click the native refresh icon (⟳) in the Testing view to re-scan all apps, or save/create/delete any `test_*.py` file for immediate tree updates. Boilerplate directories, `test_runner.py`, `public/`, `locals/`, `node_modules/`, and hidden directories are excluded, matching Frappe's own test discovery walker.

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

The static test inventory includes `A.test_ok`, `A.test_fail`, `A.test_skip`, `A.test_param` and `B.test_ok`. A comment or `helper()` is not a discovered test. When a test is deleted or renamed, stale runnable entries are automatically pruned.

## Reveal the tests relevant to your editor

Open a test file (`test_*.py`) or a DocType controller with a sibling `test_<doctype>.py` file to refresh its entries without stealing focus or executing code. From any test file you can run tests directly via the editor gutter ▶ icons, **Test: Run Test at Cursor** (`testing.runAtCursor`), **Test: Run Tests in Current File** (`testing.runCurrentFile`), or **Frappe: Bench: Run App Tests…** (`frappe-vscode.runAppTests`).

## Run a selected scope

1. Select any **App**, **Module**, **File**, **Class**, **Method**, or **Parameterized Case** in the native Testing view (or click the gutter ▶ icon in a test file). Exclusions and overlapping selections are handled cleanly without silently broadening a subset.
2. **Exact Frappe CLI mapping (version-aware):**
   - **App:** `bench --site <site> --verbose run-tests --app <app>`
   - **Module (`Module Def` of non-child DocTypes):** `--app <app> --module-def "<Module Def>"`
   - **Module folder (standalone `tests/` or mixed files):** single `--app <app> --module-list-path <file>` on Frappe v16+, or per-file `--module <dotted>` on Frappe v14/v15
   - **File:** `--app <app> --module <dotted.module>`
   - **Class:** `--app <app> --module <dotted.module> --case <ClassName>`
   - **Method(s) / Parameterized Case(s) in a class:** single `--app <app> --module <dotted.module> --case <ClassName> --test <name1> [--test <name2> …]`
3. **Pre-run checks & explicit VS Code-themed approval:** Before running or debugging, the controller checks whether `allow_tests` is enabled and whether the app's `[tool.bench.dev-dependencies]` / `dev-requirements.txt` packages (such as `responses` and `unittest-xml-reporting`) are installed in your bench interpreter. If `allow_tests` is off or dev packages are missing, a centered VS Code-themed approval dialog offers to run `bench --site <site> set-config allow_tests true` or `bench setup requirements --dev` before continuing. Every test run also displays a centered approval dialog with Host, Site, detected Frappe version, Bench root, and full command preview (Enter to confirm, Esc to cancel, auto-closes immediately).
4. **Live streaming & native Rerun Failed:** Redacted stdout/stderr streams live into VS Code's **Test Results** terminal. Use VS Code's native **Rerun Failed Tests** (`testing.reRunFailTests`) or **Debug** profile (which passes Frappe-valid `--case` / `--test` selectors to `debugpy`).

## Interpret inline results and output

Results are parsed with **version-aware attribution** keyed by full `<module>.<Class>.<method>` identity (never conflating `A.test_ok` with `B.test_ok`):

- **JUnit XML (preferred on v14/v15/v16):** When `xmlrunner` (`unittest-xml-reporting`, installed via `bench setup requirements --dev`) is importable in the bench interpreter, the controller passes `--junit-xml-output` to a temporary file for exact pass/fail/error/skip status, skip reasons, tracebacks, and millisecond durations.
- **Version-aware text parsing (`--verbose`):** When `xmlrunner` is not installed, the controller parses Frappe v14/v15 `unittest` verbose output (Python 3.10 and 3.11+ formats, correctly marking failures even when v14/v15 exits `0` locally) and Frappe v16+ `FrappeTestResult` ANSI output (`✔`, `✖`, `=`, slow-test durations, and ` FAIL ` / ` ERROR ` blocks).
- **Failure peek locations & conservative safety:** Failing assertions link directly to the deepest matching traceback line in your test file. An exit code of `0` with `Ran 0 tests` or unattributed skips is reported as an error rather than a false green pass. Output is bounded to 1 MiB and secrets are redacted before streaming or retention.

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
