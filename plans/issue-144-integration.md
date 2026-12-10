# I6 — integration and hardening

Authority: accepted #144 architecture, §§3A and 5A, #135, owner continuation 2026-12-10. I0–I5 focused gates complete at `38986323b13efc65ec405e266c15756caf796620` (all three workflows green). No live cutover, release, reusable publication or merge. PLAN owns the checklist.

## I6.1 — offline bootstrap

First qualify the already-proven Git-portable checkpoint as an explicit read-only consumption source. Add `contextcanon context --repo ROOT` as a mutually exclusive alternative to `--manifest FILE`. ROOT is the exact explicitly authorized checkout; do not infer trust from a discovered YAML file or fetch anything. Restore the exact checkpoint into a private temporary external runtime using the existing verifier; never overwrite/reuse a persistent runtime, write into the checkout, or silently substitute legacy/latest bytes. Use the same selected Node, scope label (default `project`, explicit `--scope` supported), targeted Topic/Explanation/read and Markdown/JSON/legacy renderer. Scope label is an occurrence namespace, not a new authority. This is a checkpoint reader: stale YAML/Resource bytes refuse; uncheckpointed operational changes in a separate runtime cannot be observed by this entry. Emit that limitation on stderr, preserve exact stdout. No silent fallback. Temporary storage is disposable, not canonical; fail closed if it cannot be placed outside the checkout. Tests: real offline Git clone, fresh runtime per invocation, manifest/preview/Topic/read/legacy parity, unchanged checkout, missing/corrupt/stale data and explicit scope selection. Existing oracle and legacy callers remain unchanged.

## Remaining I6 work

Production persistent write/recovery lifecycle, optional static read-only export and bootstrap adapters, headless reconciliation triggers, full fresh onboarding and #117, exact history/physical exposure, actual IDE and authenticated harness/provider, #131 normative scope and coherent RC/owner gates remain independent. No qualification claim from a simulated harness or unapproved migration.

I6.1 implementation candidate: explicit mutually exclusive checkpoint CLI, private temporary external runtime, reuse exact restore and shared graph/renderer. Bind the actual compiled observation fingerprint to the restored checkpoint index (including changes after restore); no separate projection semantics. Add focused native platform regression and real-corpus CLI proof. Qualification pending.
