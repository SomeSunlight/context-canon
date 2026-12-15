# Operator feedback for long-running operations

Rule CCW-018. A responsive interface is not necessarily a fast operation; it is an operation whose state the operator can understand.

## The contract

- Before an expected slow stage, name the action in a short message and flush it immediately. For an unexpectedly slow stage, report that stage no later than the two-second threshold, subject to ordinary scheduling. Do not require an operator to infer activity from an empty terminal.
- After two seconds of waiting, emit meaningful progress or elapsed time. Repeat at reasonable intervals (for example five seconds for CLI operations). Use actual completed units when known; an indeterminate wait indicator does not mean the underlying operation is healthy.
- Report actual outcome, including timeout, failure or cancellation, and stop the progress producer on every exit path. A started process is not proof of readiness; verify the actual postcondition before success.
- In a CLI preserve stdout for structured results and use stderr or a dedicated progress stream. Respect explicit quiet options and noninteractive contracts. Use plain flushed lines for logs; do not depend on terminal control sequences.
- In a GUI use the same state model, keep the event loop responsive, and offer cancellation only where the underlying operation supports it. Never show a fake completion percentage.
- Distinguish **waiting for operator input** (authentication, confirmation, selection) from **processing** and **completion/failure/cancellation**. Announce the required input before handing off; keep the prompt visible and stop or suspend the progress producer. Preserve interactive vendor prompts, terminal ownership and hidden secret input. Never print keys, full private command lines or sensitive payloads.
- Prefer a separate interactive preparation phase followed by a noninteractive monitored operation. Revalidate expirable prerequisites at stage boundaries. If credentials expire or unexpected interaction is needed while monitoring, stop the reporter and fail visibly or explicitly return to the input phase; never silently block for input. Do not weaken authentication, grant extra privileges, or auto-confirm to simplify progress reporting. In a GUI show a distinct actionable waiting-for-input state rather than an animated processing indicator.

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

## Reference pattern — Bash, authentication before monitored work

The first AI Workstation Linux greenfield install on 2026-12-15 exposed a concrete failure: a sudo password prompt was followed by repeated “Still running: Refresh signed Ubuntu package indexes” messages for five minutes. The command had not begun updating packages. Authentication eventually timed out.

The correction ([Linux commit ae9bf8b](https://github.com/SomeSunlight/ai-workstation-linux/commit/ae9bf8b8d9dc80c70e0d2004ba7d7a76e7a66caa), [PR #21](https://github.com/SomeSunlight/ai-workstation-linux/pull/21)) separates interactive authorization from monitored work. This excerpt uses the project's existing `step` progress wrapper and `fail` error handler:

```bash
privileged_step() {
    local label="$1"
    shift
    if ! sudo -n -v >/dev/null 2>&1; then
        printf '[..] Waiting for sudo authentication (Linux password). Enter it at the prompt; input is hidden.\n' >&2
        sudo -v || fail 'sudo authentication failed or timed out. Rerun installation to retry.'
        printf '[OK] sudo authentication complete.\n'
    fi
    step "$label" sudo -n -- "$@"
}

privileged_step 'Refresh signed Ubuntu package indexes' apt-get update
```

Check existing authorization without prompting; if necessary, authenticate with the foreground vendor prompt and no heartbeat. Only after successful authorization start the monitored, noninteractive command. Repeat the check before subsequent privileged stages, since a long-running operation can outlive cached authorization. The final `sudo -n` is essential: expiration between validation and execution causes a visible failure, not another hidden prompt. Authentication policy and permissions remain unchanged. This example assumes the target command itself is noninteractive; sudo flags alone cannot suppress prompts from child programs. For other tools, use their supported noninteractive option or explicit prompt-aware handoff. For unattended execution, fail with a useful prerequisite diagnostic rather than requesting input.

The owner confirmed the installation and UI worked after this correction and the separate Windows repeat-install identity fix ([Windows commit 5deb8cd](https://github.com/SomeSunlight/ai-workstation/commit/5deb8cd7605d4c28f6de4d99e336bda4f968b538), [PR #92](https://github.com/SomeSunlight/ai-workstation/pull/92)). The Linux offline regression tests authentication ordering, cached/expired authorization and refusal on denied authentication. This is evidence for the interaction boundary, not blanket compliance: the current Linux wrapper still has a 15-second heartbeat, so the existing two-second first-feedback requirement needs separate remediation under [Linux #18](https://github.com/SomeSunlight/ai-workstation-linux/issues/18). Actual expiry during dispatch and other interactive paths remain separate verification cases.

## Verification

Exercise fast completion (no periodic line), slow completion (immediate line, feedback at threshold, recurring feedback), failure and cancellation (reporter stops), quiet/machine-readable mode (stdout remains exact), interactive handoff (no prompt interference) and honest readiness/timeout. Prefer deterministic fake clocks/events for unit tests; a bounded integration test may exercise real output flushing. For interactive preparation, verify that the prompt is announced, a delayed response never produces processing heartbeats, and denied/cancelled/timed-out authentication prevents the operation. Exercise cached and expired credentials, including expiry between validation and dispatch; check that the monitored command cannot prompt and that reporters stop on failure. Verify noninteractive invocation fails rather than requesting input. Check the actual human-visible command in a representative terminal, not only final output after process exit.

## First practical sample for new ContextCanon

This is an owner-approved real rule change, not a synthetic demo. Track [#157](https://github.com/SomeSunlight/context-canon/issues/157). The initial AIW Linux Open WebUI implementation exists; [Linux #18](https://github.com/SomeSunlight/ai-workstation-linux/issues/18) tracks the remaining local audit.

Identify actual Nodes consuming the Development Workflow version, including indirect Parents. For every applicable project, preserve the exact currently accepted source identity; review the new rule and resource, then separately assess affected artifacts and user-facing operations. Record already compliant, remediation needed, inapplicable (with reason), and unverified cases. Group related changes in project-local review work, require evidence for closure, and keep the original shared rule single-sourced. Context adoption is not proof of software compliance. No automatic project-wide code mutation or blanket acceptance.
