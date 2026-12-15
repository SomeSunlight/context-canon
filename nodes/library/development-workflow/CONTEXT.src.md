# Development Workflow — Local Context Source
<!-- ctx:node id="c4c94726-3cc7-4df6-b779-72bbf9c06f40" name="Development Workflow" version="0.3.10-draft" -->

<!-- contextcanon:format Node
Format: Node metadata follows the # title: ctx:node id="..." name="..." version="...". Preserve existing identity.
Details: CONTEXT-format.md
-->

<!-- contextcanon:source-help:intro:start -->
Edit this local Context source; ContextCanon generates CONTEXT.md from it.
Some sections use a strict syntax. The comments below show the expected format.
New Rules, Topics and Resources receive IDs automatically during build; preserve existing IDs.
See [the source format guide](CONTEXT-format.md) for examples and editing instructions.
<!-- contextcanon:source-help:intro:end -->

## Context Imports

<!-- contextcanon:format Context Imports
Format: - [Name](location) — `version` — `relationship=parent|reference`; optional indented Why:, then ctx:source metadata. Preserve exact pins; use source list/adopt/update for package identity.
Details: CONTEXT-format.md
-->

## Local Overview

<!-- contextcanon:format Local Overview
Format: Ordinary Markdown orientation, local to this Node. Any existing placement identity follows its paragraph/item; do not change it.
Details: CONTEXT-format.md
-->

Reusable workflow for carrying project development safely across long human/LLM-assisted sessions, tool failures, review rounds, and merges. It standardizes recoverable planning and review boundaries without prescribing a particular programming language, CI system, operating system, or ContextCanon baseline.

This Node deliberately does **not** compose ContextCanon Foundation. A consumer may compose Foundation and this workflow independently when both are useful; using the workflow alone must not pull unrelated framework governance transitively.

## Local Rules

<!-- contextcanon:format Local Rules
Format: ### Group, then - **Title:** Statement, then indented Why: Rationale. build adds a missing ctx:rule ID after the entry; preserve existing IDs.
Details: CONTEXT-format.md
-->

### Recoverable planning

- **Back every change with an Issue:** Before implementation, framework-context, or substantial documentation changes, ensure an Issue records why the change exists; it may be brief.
  Why: Repository history should show the reason without reconstructing chat history.
  <!-- ctx:rule id="CCW-010" -->

- **Plan a coherent change block before editing:** Before starting a new coherent development block, record a short purpose and checklist in the project's durable planning surface; use `PLAN.md` when the project follows this workflow convention.
  Why: Repository state must explain what work is in progress even if the chat, model session, or tool run disappears.
  <!-- ctx:rule id="CCW-001" -->

- **Checkpoint completed plan items immediately:** When a listed step is actually complete, mark its `PLAN.md` checkbox `[x]` immediately rather than reconstructing completion at the end of a long session.
  Why: Immediate checkpoints turn PLAN into a reliable recovery ledger instead of requiring plan archaeology after an interruption.
  <!-- ctx:rule id="CCW-002" -->

- **Keep recovery-critical knowledge in the repository:** Put decisions, active constraints, accepted state, and next steps needed to resume work in repository documentation such as `PLAN.md`, `STATE.md`, or the project's equivalent rather than relying on chat history or model memory.
  Why: Long conversations and agent sessions are transient; the repository is the durable shared recovery point for humans and tools.
  <!-- ctx:rule id="CCW-003" -->

- **Resume recent explicit continuation without re-proving unchanged state:** When the project owner resumes work after a short conversational interruption, explicitly says to continue, and reports no intervening repository changes, continue from the last established branch/PR state unless a repository operation gives evidence that it changed. Do not spend a new work cycle re-checking already established repository facts merely to prove that nothing happened.
  Why: In a controlled single-owner workflow, repeated defensive re-verification consumes the useful working window without adding evidence. Any stated or observed intervening change still invalidates this assumption.
  <!-- ctx:rule id="CCW-007" -->

### Transparent machine semantics

- **Mark machine-significant Markdown explicitly:** When Markdown is also parsed, compiled, extracted, or otherwise given machine-significant meaning, every field or wording whose value affects machine semantics must live in an explicitly marked machine structure rather than being inferred from ordinary presentation prose. Keep that machine significance recognizable in rendered and review surfaces; rendering may style or summarize the control structure, but must not make the machine/human boundary indistinguishable.
  Why: Humans must be able to tell which Markdown is freely editable presentation and which content participates in operational semantics; hidden parser contracts turn harmless-looking prose edits into surprising behavior.
  <!-- ctx:rule id="CCW-012" -->

- **Render repository-local Markdown links URL-safely:** When writing Markdown links to repository-local files or directories, keep the real filesystem path as the semantic source of truth but percent-encode the Markdown link destination as a URI path instead of embedding raw spaces or Markdown/URL-sensitive path characters.
  Why: Valid repository filenames can contain spaces, `#`, `%`, parentheses and other characters that Markdown consumers parse differently; URL-safe link destinations keep links portable across IDEs, GitHub and other renderers without forcing artificial filename restrictions.
  <!-- ctx:rule id="CCW-015" -->

### Filesystem robustness

- **Treat directory cleanup as best-effort, but authoritative data as strict:** For tool-owned disposable directories, use a shared bounded-retry deletion method, tolerate empty leftovers from temporary filesystem locks, and retry later. Never follow links or remove unknown files; fail on missing or corrupt authoritative data. Follow the detailed method in `docs/filesystem-cleanup.md`.
  Why: Windows antivirus/indexers and other concurrent processes can outlive a cleanup attempt. One transient lock must not break a later unrelated build, but cleanup tolerance must never hide lost project data.
  <!-- ctx:rule id="CCW-016" -->

### Proportional verification

- **Batch related edits before expensive final verification:** For one coherent correction block, make the related authoring/code changes and run proportionate focused checks first; do not repeat the project's most expensive generated-output, integration, packaging, or full verification cycle after every micro-edit.
  Why: Final verification is valuable, but repeating it on superseded intermediate heads adds ceremony without increasing confidence in the candidate that will actually be reviewed or merged.
  <!-- ctx:rule id="CCW-004" -->

- **Use owner-approved Fast Track blocks without weakening the final gate:** When the project owner explicitly approves a coherent implementation scope and says intermediate product review is unnecessary, mark the Fast Track as active in the durable PLAN with its scope and exit condition, keep recovery checkpoints and focused verification inside bounded work blocks, and defer repeated PR-description polish, full CI, generated-output regeneration, and other review ceremony until the coherent review candidate. When the Fast Track ends, record that closure before returning to ordinary review cadence.
  Why: Explicit delegation can remove intermediate coordination cost without sacrificing recoverability. Visible start/scope/exit/closure boundaries prevent a long single-worker Fast Track from becoming undocumented process state, while final human review and exact-head merge verification remain unchanged.
  <!-- ctx:rule id="CCW-009" -->

- **Require exact-head green verification at the merge gate, not the first review gate:** A coherent development block may be presented for project-owner review while understood and disclosed CI failures or generated drift remain. After explicit project-owner approval and before merging, require the exact current head to pass the project's complete merge-gate verification, including zero generated drift when generated canonical output is part of the project contract.
  Why: Human review should happen before spending finalization effort on a candidate that may still change, while the accepted branch remains protected by a strict reproducibility gate.
  <!-- ctx:rule id="CCW-005" -->

- **Prefer editable installs for repeated owner testing:** When actively testing an installable Python tool from a development checkout, prefer one editable install (`uv tool install --editable .`) and pull subsequent revisions with Git rather than reinstalling each version, when the environment supports it.
  Why: This keeps the owner-test loop short and makes the tested command follow the current checkout.
  <!-- ctx:rule id="CCW-013" -->

- **Expose development provenance without micro-bumping releases:** When an executable tool is tested from a changing Git checkout, keep its release version stable until a real release/version boundary, but make runtime version output identify the current VCS state with the branch/ref when available, commit identity, and dirty state. Treat the commit identity as authoritative and the branch/ref as human orientation; release artifacts without checkout metadata still report the canonical release version.
  Why: Humans and agents must be able to distinguish different development code behind the same release baseline without turning every branch, documentation edit, or review iteration into release-version ceremony.
  <!-- ctx:rule id="CCW-014" -->

- **Check remote versions only on request:** Keep --version fully offline and report the exact installed Git identity when available; for executable tools where remote currency matters, provide an explicit read-only version check. Compare exact commits with the selected remote branch, distinguish behind/ahead/diverged, and report unknown rather than guessing when verification is impossible.
  Why: Operators need a fast trustworthy check during active development without automatic network access, covert updates, or confusing an unchanged release label with the executing code revision.
  <!-- ctx:rule id="CCW-017" -->

### Operator experience

- **Keep operators informed during long-running operations (practical sample for new contextcanon, to be implemented everywhere):** Announce potentially slow user-facing operations before starting them and flush the message immediately. If an operation is still pending after two seconds, provide visible, meaningful status or elapsed-time feedback; repeat at reasonable intervals until completion, failure or cancellation. Prefer actual progress when measurable, never invent percentages or claim success before verification, and preserve quiet/machine-readable output. Explicitly distinguish waiting for operator input from active processing: announce required interaction before starting it, keep progress output out of prompts, and resume monitored work only when interaction succeeds.
  Why: An operator must be able to distinguish normal waiting from a stalled application and understand what is happening without inspecting logs or process monitors.
  <!-- ctx:rule id="CCW-018" -->

### Human review gate

- **Expand change scope explicitly:** Applicable Context constrains a task; it does not silently expand its writable scope.
  Why: A local task must not acquire wider impact merely because broader Context was loaded.
  <!-- ctx:rule id="CCW-011" -->

- **Do not merge without explicit project-owner approval:** Keep a review PR or equivalent change set open until the project owner explicitly approves the reviewed result.
  Why: Green automation proves only the properties it checks; it does not prove that the product, architecture, or documentation is acceptable to its human owner.
  <!-- ctx:rule id="CCW-006" -->

### Accepted baseline

- **Close the post-merge baseline checkpoint before new development:** After a reviewed change is successfully merged into the accepted branch, reconcile the durable repository state that records the accepted baseline before starting the next coherent development block. Record the merge outcome in `PLAN.md`, update `STATE.md` or equivalent current-state documentation, and refresh README/CHANGELOG or review-status wording made stale by the merge when applicable.
  Why: The merge itself creates project facts after the merge candidate was frozen. Without a post-merge checkpoint, the accepted code can be correct while recovery documentation still describes the pre-merge state.
  <!-- ctx:rule id="CCW-008" -->

## Local Topics

<!-- contextcanon:format Local Topics
Format: ### Title, condition text, Required: and/or Optional:, then - Resource: `path` or - Context Node: `node-path`. Resource may have indented Why:. build adds missing Topic/Resource IDs after their entries; preserve existing IDs.
Details: CONTEXT-format.md
-->

### Executing a development block

When planning, resuming, checkpointing, reviewing, testing, finalizing, merging, or closing the accepted baseline for a coherent development block:

Required:
- Resource: `docs/change-workflow.md`
  <!-- ctx:resource id="RESOURCE-AF854839DFA0" -->
<!-- ctx:topic id="CCW-TOPIC-CHANGE-WORKFLOW" -->


### Implementing executable version identity

When adding or changing `--version`, package version lookup, Git checkout provenance, or an opt-in remote version check for an executable Python tool:

Required:
- Resource: `docs/version-provenance-python.md`
  <!-- ctx:resource id="RESOURCE-7C6F7E4D126B" -->
<!-- ctx:topic id="CCW-TOPIC-VERSION-PROVENANCE" -->


### Publishing contributions to external GitHub repositories

When preparing or publishing an issue or pull request in an external GitHub repository, especially when the connected GitHub integration cannot write:

Optional:
- Resource: `docs/external-github-publication.md`
  Why: A reusable, non-mandatory best practice for authenticated GitHub CLI publication and alternatives, without assuming organization-level GitHub App permissions.
  <!-- ctx:resource id="RESOURCE-5254ABE40EF8" -->
<!-- ctx:topic id="TOPIC-B962FDA5CF65" -->

### Resilient filesystem cleanup

When implementing, modifying, reviewing, or troubleshooting deletion of generated or temporary files and directories on Windows, WSL or Linux:

Required:
- Resource: `docs/filesystem-cleanup.md`
  <!-- ctx:resource id="RESOURCE-CCW-FS-001" -->
<!-- ctx:topic id="CCW-TOPIC-FILESYSTEM-CLEANUP" -->


### Progress feedback for long-running operations

When designing, implementing or reviewing a user-facing action that may block, including startup, network calls, downloads, builds, backup, verification, or shutdown:

Required:
- Resource: `docs/operator-progress.md`
  Why: Reusable implementation and verification patterns for immediate stage messages, elapsed-time feedback, interactive handoff, cancellation and output contracts.
  <!-- ctx:resource id="RESOURCE-CCW-OPERATOR-PROGRESS" -->
<!-- ctx:topic id="CCW-TOPIC-OPERATOR-PROGRESS" -->
