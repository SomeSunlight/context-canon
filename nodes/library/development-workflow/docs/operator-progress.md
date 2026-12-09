# Operator feedback for long-running operations

Rule CCW-018. A responsive interface is not necessarily a fast operation; it is an operation whose state the operator can understand.

## The contract

- Before an expected slow stage, name the action in a short message and flush it immediately. For an unexpectedly slow stage, report that stage no later than the two-second threshold, subject to ordinary scheduling. Do not require an operator to infer activity from an empty terminal.
- After two seconds of waiting, emit meaningful progress or elapsed time. Repeat at reasonable intervals (for example five seconds for CLI operations). Use actual completed units when known; an indeterminate wait indicator does not mean the underlying operation is healthy.
- Report actual outcome, including timeout, failure or cancellation, and stop the progress producer on every exit path. A started process is not proof of readiness; verify the actual postcondition before success.
- In a CLI preserve stdout for structured results and use stderr or a dedicated progress stream. Respect explicit quiet options and noninteractive contracts. Use plain flushed lines for logs; do not depend on terminal control sequences.
- In a GUI use the same state model, keep the event loop responsive, and offer cancellation only where the underlying operation supports it. Never show a fake completion percentage.
- For an interactive vendor process, announce the handoff and leave the vendor prompts and output intact; do not interleave heartbeats with input prompts. Never print keys, full private command lines or sensitive payloads.

## Reference pattern — Python, blocking noninteractive operation

This pattern is adapted from the first real implementation in [AI Workstation Linux PR #17](https://github.com/SomeSunlight/ai-workstation-linux/pull/17) (accepted 2026-12-09). The original helper used flushed stdout for its human-only CLI; the generic pattern below defaults to stderr so machine-readable stdout remains usable. This is a reference method, not a required library dependency or a claim that all target tools use Python.

```python
from contextlib import contextmanager
import sys
import threading
import time


@contextmanager
def progress(message, *, enabled=True, stream=None, first=2.0, interval=5.0):
    if not enabled:
        yield
        return

    if first <= 0 or interval <= 0:
        raise ValueError("Progress intervals must be positive")

    stream = sys.stderr if stream is None else stream
    started = time.monotonic()
    done = threading.Event()
    print(f"[..] {message}", file=stream, flush=True)

    def report():
        delay = first
        while not done.wait(delay):
            elapsed = int(time.monotonic() - started)
            print(f"[..] {message} — still waiting ({elapsed}s)",
                  file=stream, flush=True)
            delay = interval

    worker = threading.Thread(target=report, daemon=True)
    worker.start()
    try:
        yield
    finally:
        done.set()
        worker.join()
```

Wrap only noninteractive stages. Use a timeout appropriate to the underlying call; the heartbeat is not a watchdog and does not cancel it. Serialize output if other workers write to the same stream; do not nest multiple reporters. For a fast or asynchronous operation where native progress events exist, prefer them to a second thread. For Bash or PowerShell, use the same stage/timeout semantics with native job polling or existing process-progress mechanisms rather than forcing this Python pattern into the project.

```python
with progress("Starting service"):
    start_service()

with progress("Waiting for service readiness"):
    wait_for_health(timeout=180)  # raises on failure/timeout

print("[OK] Service is ready", file=sys.stderr, flush=True)
```

The caller handles errors and cancellation and supplies a useful recovery hint. Avoid a blanket success message in the context manager.

## Verification

Exercise fast completion (no periodic line), slow completion (immediate line, feedback at threshold, recurring feedback), failure and cancellation (reporter stops), quiet/machine-readable mode (stdout remains exact), interactive handoff (no prompt interference) and honest readiness/timeout. Prefer deterministic fake clocks/events for unit tests; a bounded integration test may exercise real output flushing. Check the actual human-visible command in a representative terminal, not only final output after process exit.

## First practical sample for new ContextCanon

This is an owner-approved real rule change, not a synthetic demo. Track [#157](https://github.com/SomeSunlight/context-canon/issues/157). The initial AIW Linux Open WebUI implementation exists; [Linux #18](https://github.com/SomeSunlight/ai-workstation-linux/issues/18) tracks the remaining local audit.

Identify actual Nodes consuming the Development Workflow version, including indirect Parents. For every applicable project, preserve the exact currently accepted source identity; review the new rule and resource, then separately assess affected artifacts and user-facing operations. Record already compliant, remediation needed, inapplicable (with reason), and unverified cases. Group related changes in project-local review work, require evidence for closure, and keep the original shared rule single-sourced. Context adoption is not proof of software compliance. No automatic project-wide code mutation or blanket acceptance.
