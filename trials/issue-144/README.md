# ContextCanon #144 — technology trial

**Disposable workspace, not ContextCanon production.** A Python/Pydantic application service reads and writes the same YAML files for CLI and browser. FastAPI exposes OpenAPI; React/TypeScript/Vite builds static assets; TanStack Virtual renders a lazy occurrence tree. This is a technology and UX experiment only.

## Start once (PowerShell 7, Linux, WSL)

Prerequisites: Git, uv, Python >= 3.11, Node.js >= 20 with npm (only for building the GUI). From an independent checkout of the review branch:

    cd trials/issue-144
    uv sync
    npm install
    npm run build
    uv run python trial.py --workspace workspace-demo init
    uv run python trial.py --workspace workspace-demo serve

Open the **exact URL printed by serve**, including its access token fragment. Bind is 127.0.0.1 only. Stop with Ctrl+C. With WSL, use a browser able to reach that WSL loopback via local forwarding; native Windows is the simplest alternative. Subsequent runs only require the serve command. CLI needs neither Node nor a running server. The prototype never uses the production package or a real repository as its workspace. For a clean reset, initialize a different new directory (e.g. workspace-demo2); existing paths are refused, not deleted.

## Five-minute owner test

1. Expand GitHub workflow and Defaults in Imports. Development Workflow appears twice (r1 and r2). Click a Parent badge, inspect the binding, then open the target. Inspect Consumers for the chosen revision. Return to Project and select Llama Dispatcher.
2. In Address explorer enter DW#17 and Resolve. Both exact revisions must be visible, not an arbitrary winner. Click one result to open the immutable origin. Return to Dispatcher; try F#3 and completion DW#. Local #2 is a Question, not a Rule. GitHub issue prose is not automatically parsed.
3. Add a Rule with a title and Markdown. Preview, then Apply to YAML. Edit its title; the number and canonical identity must remain stable. Open the Resource to inspect recursive fields. Try a link preview (cancel if desired).
4. In a second terminal in the same directory, run the following CLI commands. The GUI-created element should appear. Open the YAML file in an editor, change the rule text, save, then click Reload YAML. It must show the file's actual new value.

       uv run python trial.py --workspace workspace-demo show dispatcher--draft
       uv run python trial.py --workspace workspace-demo resolve dispatcher--draft DW#17
       uv run python trial.py --workspace workspace-demo complete dispatcher--draft DW#
       uv run python trial.py --workspace workspace-demo graph workflow--r1 --direction consumers

5. Deliberately cause a conflict: preview another edit in the GUI, change and save the same YAML file externally, then Apply to YAML. Expect HTTP 409, your unsaved GUI values preserved and an explicit reload option. Reload to see the external version.

CLI writes: copy the expected SHA from show and the element id, save a command.json file using the following shape, substituting the real SHA/id (omit element_id for action add). The file can be anywhere you explicitly choose; the command may only write the initialized workspace.

    {
      "key": "dispatcher--draft",
      "expected": "REPLACE_WITH_SHOW_EXPECTED",
      "action": "edit",
      "element_id": "REPLACE_WITH_ELEMENT_ID",
      "kind": "Rule",
      "title": "Edited by CLI",
      "text": "Markdown from the command line",
      "details": {}
    }

    uv run python trial.py --workspace workspace-demo preview command.json
    uv run python trial.py --workspace workspace-demo apply command.json

Reload in the GUI. OpenAPI is available at /api/openapi.json with the x-trial-token header. The URL fragment is never sent by the browser to the HTTP server.

## Verification

    uv run python -m pytest -q -s
    uv run playwright install chromium

For the real browser test set TRIAL_BROWSER=1:
- PowerShell: $env:TRIAL_BROWSER = '1'; uv run python -m pytest -q -s
- Bash: TRIAL_BROWSER=1 uv run python -m pytest -q -s

The test suite covers direct file / API / CLI writes, stale requests, concurrent cooperating writers, identity reuse, duplicate aliases, missing/malformed files, Parent cycle rejection, scope, local API guard, browser navigation and actual round trips. The timing test prints a real small-fixture completion duration; do not extrapolate it to 10,000 nodes. Browser test is skipped unless explicitly enabled.

## Design observations to evaluate (not accepted architecture)

- Six synthetic YAML documents (including two versions of the same Node) are the authority. There is no database or separate frontend store. The editable draft revision label is not an accepted snapshot: its file SHA changes after edits. r1/r2 are read-only through controlled commands, not cryptographically sealed historical packages. Direct file editors remain outside that guarantee.
- The navigator keeps occurrence paths; exact repeated identity/revision deduplicates in resolution, differing revisions and duplicate aliases do not. Qualified addressing is case-insensitive, includes informational paths for navigation only, and intentionally makes no normative inheritance claims. Missing reachable imports make qualified resolution incomplete; no automatic rebinding. Number allocation has a per-file high-water mark and serialized writes, not distributed allocation or collision repair. YAML reordering/renaming preserves identity if the author preserves the ID/number. Deleting via API never reuses numbers. Manual edits can violate historical allocation.
- Commands use a byte SHA as an optimistic precondition; preview writes nothing and apply revalidates under a cooperating lock with atomic file replacement. Direct editing is supported via explicit reload. A non-cooperating external writer can still race between the last hash check and replace. No filesystem watcher, merge editor, cross-file transaction, hostile local filesystem sandbox, or crash-recovery lock protocol. If a process crashes leaving .write-lock, confirm all trial writers have exited before manually removing that single lock file. YAML is rewritten by PyYAML on controlled writes; comments/style are not preserved.
- Loopback, Host and Origin checks, random per-launch token and text-only rendering mitigate accidental exposure. Use trusted local fixture files only; not a hardened multi-user service. No remote deployment or secret data. File scope is a new explicitly marked workspace, fixed filename syntax, no path browsing or symlink support.
- UI: plain textarea for Markdown (CodeMirror not yet tried); recursive fields edit existing object keys and list items, not a universal schema/form builder. Search filters Node titles/aliases; address completion resolves scoped elements. Lazy expansion is capped at depth 20 and 1,000 visible occurrences; the backend currently reparses up to 1,000 Node documents per catalog query. Virtual rendering is not a promise of indexed query performance. No impact/governance, production compiler, history, migrations or full MVR.
- Dependency versions are direct pins in pyproject.toml and package.json; initial sync/install resolves transitive versions, not a committed lockfile. Build output is ignored. No package installation into the production environment. Use the trial checkout independently.
- Alternatives for later review: CodeMirror vs textarea; separate immutable objects vs per-revision files; alias per edge vs per Node; preserved YAML comments (ruamel) vs canonical rewriting; deterministic scoped indexes and exact revision bindings; local distribution of prebuilt frontend assets. The architecture review must decide these, not this prototype.

Next gate: owner assesses ergonomics and technical viability; review the consolidated target architecture afterwards. No automatic merge or migration; #144 remains open.

## Second prototype — UX vision (owner decision 2026-12-02)

The original technology trial above remains unchanged in purpose. The second UI is a **disposable, in-memory interaction sketch**, not the shared API's persistence proof. It uses Ant Design 6 Tree, Splitter, Segmented, Form, Modal and system theme. No handwritten tree interaction implementation. Real Dispatcher source at `9b3ede3` supplies Nodes, 40 rules, overviews and selected file paths. Exact legacy IDs are retained in the fixture. Short addresses, status facts, unbound candidate, document dependency proposals, grouped changes and all editing are illustrative. No remote discovery or live governance. Python import edges are inspected from source. Actual Defaults is a Child; the fictional second Parent is gone.

For the existing detached trial worktree, from this directory:

    git fetch origin
    git switch --detach origin/research/144-technology-trial
    npm install
    npm run build
    uv run python trial.py --workspace workspace-demo serve

Open http://127.0.0.1:8765/ux.html (static sketch, no access token required; the original technical trial still needs the token). If the server is already running, stop it before rebuilding. If this is a fresh checkout initialize the workspace as above. Refresh resets all UX edits; they never touch workspace YAML or the real Dispatcher project.

Try Parents: select Dispatcher Code (long document); expand its Rules and Ctrl+select several; double-click a linked Node to inspect the relationship. Drag the unbound GitHub Local candidate onto a consumer Node to propose a Parent/Reference. The standard tree connection is represented by the child occurrence; no separate graphical edge hit-target. Dependencies: drag a provider file onto a consumer file, inspect the relationship. Changes: observed, planned and grouped work. Add a rule and select one of the three candidate producer-intent classes; view derived example state. The information icon explains the interaction on demand. Discovery boundaries only simulate discovery. System dark mode follows browser/OS preference. Browser/keyboard and native HTML DnD capabilities are those of the library; touch DnD and full edge editing are not proven. Read [UX brief](../../plans/issue-144-ux-trial.md) and [working glossary](../../plans/issue-144-glossary.md).

Next: coarse owner UX review before architecture sign-off. No production schema, migration or MVR decision.

## Owner-reported npm warnings (2026-12-02)

Do not install dependencies with `NODE_TLS_REJECT_UNAUTHORIZED=0` or `strict-ssl=false`. Restore certificate verification in the local environment; if an authorized enterprise proxy is involved, use its trusted CA via supported Node system CA settings or NODE_EXTRA_CA_CERTS. The trial does not configure TLS. Treat packages fetched with disabled verification as untrusted until cleanly reinstalled with verified TLS and a fresh cache. Do not use `npm audit fix --force` blindly. Run `npm audit` to identify the actual advisory. Vite 6.3.5 is known vulnerable; pin 6.4.6 within the existing major and verify audit/build/tests. This is not proof that all dependencies are free of vulnerabilities. CI now runs an explicit high-severity audit. New npm versions can warn about unapproved esbuild install scripts; do not blanket-approve scripts. If the build works without the script, no approval is needed for this trial. Review exact resolved versions before any necessary targeted approval.

The repeated Ant Design `"use client"` messages are a React Server Components directive that Rollup can ignore in this client-only build; filter only this specific diagnostic for Ant Design and its icons, not other warnings. The chunk-size warning remains visible and is not a security or build error; evaluate distribution and performance after UX decisions. A verified committed npm lockfile and npm ci are still outstanding; do not fabricate a lockfile from an unverified install.
