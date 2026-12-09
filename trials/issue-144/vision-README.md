# ContextCanon — Vision Preview (#149)

**Disposable owner experiment.** One typed graph, composable lenses, a long document/editor and one in-memory simulation. No actual project writes, production implementation, migration, generated Context change or merge. The previous `index.html` and `ux.html` remain unchanged. The prototype itself is deliberately plain HTML/CSS/JS, no npm/build step or backend, because this round evaluates product vision rather than frontend technology. It does not overturn the provisional React/Ant Design technology decision.

## Launch

From a separate checkout of `research/149-vision-preview`:

    git fetch origin research/149-vision-preview
    git switch --track origin/research/149-vision-preview
    cd trials/issue-144

Open `vision.html` directly in your browser (double click; in PowerShell `Start-Process .\vision.html`). Alternatively:

    python -m http.server 8765 --bind 127.0.0.1

Then open **http://127.0.0.1:8765/vision.html**. Stop the optional server with Ctrl+C. No network needed in the browser unless you deliberately open a source link. Reset clears everything in memory. The prior Vite entry points and trial API are not involved; the new entry is not part of their npm build.

## Owner tour

1. **Light.** Start with Llama Dispatcher, six local rules and inherited material on demand. Expand Dispatcher Code (17 local rules), Defaults (actual Child, zero local rules), GitHub and Development Workflow. Select a rule to read its exact content and rationale, then Ctrl/Cmd-click another; normal click replaces selection. Gray short aliases are illustrative, exact IDs in the document. Try a local rule edit/proposal or a personal note. Nothing writes files or changes effective inherited material.
2. **Combine.** Toggle Artifacts and Impact alongside Knowledge. Browse actual folders, including ones without Context, and selected section-level dependencies. Select a Parent edge to inspect its exact accepted digest; propose a different profile/selection/handling, but do not silently accept it. Show mock diamond adds an illustrative path from DW directly to Dispatcher; the real accepted graph remains unchanged. Use Raw with object/edge filters and upstream/downstream inspection. Scope is independent of selection. Physical containment is not semantic inheritance.
3. **Play.** The top story strip is a shortcut into the same graph, enabling the relevant lens and opening local groups. Start with Change, then accept the simulated contract A. C becomes ready; B still waits for the counter decision. B and C have shared contract / test-file scope; D has unknown write scope. Answer the decision (unknown is not zero), observe that B remains blocked until Apply. Copy a generated task brief or short Issue reference. No assistant launches.
4. **Result.** Try a stale result, record/import the current sample result, then try its duplicate. No automatic verification. Independently record mock specification and standards reviews, then explicitly accept the result. Compare PLAN, STATE, HISTORY, TASK, CHANGES, DECISIONS, REVIEW and RESULT projections under Work/Tasks/Learning. These all derive from the same state. The graph does not mark all reachable objects dirty.
5. **Learn.** Open the candidate lesson, propose a rule/check, approve a local draft; inspect its new Rule in Dispatcher Code. No automatic publication. Explore variant selection, multi-source interpretation and external-harness sketch in Learning. Reopen the original Light view, then Reset to start over.

## Fixture provenance and coverage

Frozen Llama_Dispatcher commit [9b3ede3](https://github.com/SomeSunlight/Llama_Dispatcher/tree/9b3ede3ce209f81d72c5db16b798add6424eefde), identical to #147. Source data in `vision-data.js`: three complete local authoring sources, exact local and inherited rule records from package manifests, known direct imports, resource-origin maps, resource bodies, paths and selected document bodies. No production converter. All known pin digests in the four manifests were cross-checked (GitHub carrier against root; Development Workflow against GitHub/root; both children against root).

| Context Node | Rules (local origin) | Topics | Topic resources | Source |
| --- | ---: | ---: | ---: | --- |
| Llama Dispatcher 0.1.4-draft | 6 | 0 | 0 | CONTEXT.src.md |
| Dispatcher Code 0.1.3-draft | 17 | 1 | 1 | src/CONTEXT.src.md |
| Defaults 0.1.3-draft | 0 | 0 | 0 | defaults/CONTEXT.src.md |
| GitHub 0.1.9-draft | 1 | 0 | 0 | .context/versions/dbdfd1055f0f7f14/CONTEXT.md and package manifest |
| Development Workflow 0.3.8-draft | 16 | 3 | 3 | exact inherited material in accepted GitHub package manifest |
| Total | 40 | 4 | 4 | |

The actual direct Parent chain is Development Workflow → GitHub → Llama Dispatcher → Dispatcher Code and Defaults. There is no actual diamond in this snapshot; the extra edge is explicitly mock. Foundation is not an implicit Parent. Exact DW standalone authoring source/overview is not present in this fixture; the accepted inherited statements, rationale, groups, topic targets and digests are retained. We do not claim that further external discovery is complete. No explicit overrides/removes occur in these manifests. Raw local overview/state IDs and unresolved questions remain available, not reinterpreted as current live facts. The package manifest records resource SHA-256; connector text retrieval is not independent byte-for-byte hash verification. Four Topic resource bodies and their origin records are included; not all historical carrier resources. 105 tracked path entries excluding generated/internal directories and private instance contents. Three inspected documents (S03, S04 and runtime ownership contract) are embedded with heading-level sections; other files are path/blob identity only, linked to frozen GitHub sources. Eleven artifact edges are taken from prior inspected fixture; observed imports vs proposed semantic edges distinguished. All operational task, result, review, lesson, status and variant examples are simulated. The snapshot may differ from current Dispatcher operational state.

## Priority map

| Lens | Visible demand (PR #148, head ffbb7d8) | Deliberately not implemented |
| --- | --- | --- |
| Knowledge | P0 local authoring, exact IDs, rules/topics/resources, imports, history cues, local draft, Light | Actual CLI/API/source persistence, publication, onboarding parity, migration |
| Impact | P0 pending local changes, independent baselines, exact Parent/Reference profiles, proposal, autonomy; P1 lineage/impact | Real change detection, policy, version diff engine, generalized propagation |
| Artifacts | P1 actual physical folders, selected files/sections, typed edges, proposed dependency | Full artifact catalog or stable production section anchors |
| Work | P0 continuity, PLAN/STATE/HISTORY and local grouping; P1 coordination | External authority sync, general work engine |
| Tasks | P0 goal, reads, scope/readiness, decision answer/apply, brief, mock structured result/reconciliation | Real task enforcement, semantic context selection, execution, complete result schema |
| Learning | P0 independent reviews, explicit lesson promotion, P1 comments, variants, skill/check guidance; P2 interpretation and adapter sketch | Actual verification, collaborative history, runtime telemetry, model/agent management |

## Checks

Connector environment: JavaScript syntax parsed and executed from the committed files with a minimal DOM stub. Internal integrity smoke returned 511 graph objects (including selectable edge records), 283 edges, zero unresolved endpoints. Twelve focused checks passed: integrity/readiness, entry links, combined lenses, modifier/ordinary selection, mock diamond, brief, stale/duplicate handling, lesson promotion, shared state and reset. This is **not** a real browser/layout/clipboard test. Shift-range and actual clipboard/browser accessibility still need real browser evidence.

Separate browser smoke (`vision-smoke.py`) and dedicated CI (`.github/workflows/issue-149-vision.yml`) were added without changing the old trial workflow. Run locally with the existing optional test dependencies:

    uv sync
    uv run playwright install chromium
    uv run python vision-smoke.py

Optional screenshot: set VISION_SCREENSHOT to an output PNG path. No build step for the new entry; syntax checks are `node --check vision-data.js` and `node --check vision.js`. No npm install/audit or security-setting change is necessary to run it. Old #147 checks remain independent and may still show their previously known locator issue.

## Review questions — not acceptance criteria for production

- Does switching layers on the same tree feel like changing what you see rather than entering a new module?
- Does Light feel complete enough alone? Which overlays should be one click away, or merged?
- Are the left-hand object graph and right-hand document a sufficient primary UI, or do tasks/decisions need another compact projection?
- Does local work remain autonomous while cross-Context obligations are understandable? Is the distinction between change, finding and work obvious?
- Does the generated handoff replace the hand-written continuation prompt in practice? What is missing for real work?
- Which interactions create unnecessary bureaucracy? Which would materially improve daily work?

Next gate: owner explores and revises the vision; consolidate thematic architecture only after feedback. No production implementation or merge authorized.

## Owner review — focused workspace (2026-12-05)

Start in Llama Dispatcher. The context selector and Imports from / Used by strip switch focus; Full context graph restores the hierarchy. Files shows frozen physical paths; src and defaults have folder icons. Overview sits immediately below each context; Rules and Knowledge are separate. CONTEXT, PLAN, STATE, CHANGES and HISTORY are always available in the Llama Dispatcher Working documents group. Other views still follow their lenses. Clearing search reveals the selected item; a breadcrumb shows its location. Inherited rules uses original identities grouped by owner; Go to original rule switches focus. Local override drafts are not effective. No source rules moved or rewritten. The uv rule and small-change wording remain editorial examples. Open questions: live filesystem browsing, progressive loading, relation authoring, override semantics and consistent plain English throughout. No production change or migration.

## Second owner review (2026-12-05)

Harness-independent, inspectable project memory is the main driver; see architecture overview. Issues are the concrete units (internal Task IDs remain unchanged); Plans group them; Decisions are separate. Overview appears once below every Context title; missing source text stays visibly missing. Inherited rules precede local rules. Working documents have linked information and a separate copyable file preview (illustrative, not a complete generator). Files shows related files and their containing folders; raw inventory remains. Small warning markers on affected source/code/test objects link to underlying change records in their details; not a policy engine. Raw offers session-only recent changes, not repository history. Learning shows a clearly invented chat, source excerpts, a group, two independent interpretations and a shared candidate lesson. Links can be followed upstream/downstream in successive bounded steps in the detail pane, not yet drawn across the tree. The chat is not evidence; no private transcript or actual skill exported. See architecture overview for remaining work, including external Issue authority, general propagation and portable skill authoring.

## Third owner review (2026-12-06)

The Context and Updates lenses use simpler names. Browser-like Navigation appears before content with related source/consumer links and session Back/Forward; no persistent URL yet. Issues start with a human-readable goal; optional Agent ticket (not needed / draft / ready / waiting / done) keeps execution instructions separate. Decisions show the question, simulated requester and work context, choices, application and what they enable. Local change vs updates to check, proposed/accepted/diff example, and object/Context session history are explicit; the example does not claim a real newer accepted source. Linked view and sample .md tabs are prominent. PLAN/STATE/ARCHIVE share Issue cards and derive from one status; the prototype classifies ready/unknown as plan, blocked/reported as state, accepted as archive (not actual running state). Lessons can create a follow-up Issue; no automatic distribution. Existing task IDs and simulation remain. No actual agent execution, issue sync, file generation or production changes.

## Fourth owner review (2026-12-07)

Browser address bar replaces the visible scope selector; Library, Back/Forward, History and Favorites. Real read-only library sources and official Contexts at ContextCanon commit `5224bc17636c59209a23d62147bd1197baf2a9fd`: Foundation, Development Workflow, GitHub, GitHub Local, Gateway; Gateway PLAN/STATE retrieved text at that historical commit. Linked view parses local rules only; full official text available in file tab. Revision-scoped view keys avoid replacing Dispatcher accepted versions of the same Node. Declared Parent relationships are not verified package bindings. Address resolution is static for bundled paths, URLs, names and illustrative cc:// addresses only. No real filesystem/remote discovery, durable browser history or import/adoption. Unknown state is not empty state. No writes to library/project data.

## Fifth owner review (2026-12-07)

Native browser navigation rather than an internal address bar: Library first in toolbar, Current Context lens, no Navigation/Last visited block. Fragment routes support single-object selection and Library; browser owns history/bookmarks. Library page shows personal workspace vs available Contexts, add/remove entries and register/remove source paths or repo URLs, including the recursive local-folder concept. Bundled matching only; arbitrary source registrations are explicitly not scanned, workspace is session-only, removing source registration does not remove selected entries in this sketch. No project imports, data or pins are changed. Relationship headings are relative to the current Context, e.g. Inherits from Development Workflow, with a plain-language summary and collapsed technical/source details. The declaration-vs-verified-binding limitation remains explicit. No production changes.

## Sixth owner review (2026-12-07)

Click `?` beside issue readiness, ticket and decision/result/review/lesson/variant/update status. Shared descriptive catalog in `vision-guidance.js` shows current meaning, dynamic next steps with links, sample process paths, all states and JSON. No workflow engine, actual agent launch or authorization. Tree status has a short hover description; select the item for full guidance. Sources lens: open Example security policy or Example chat · Playwright setup (both illustrative, not real policy or transcript), compare marked passages and alternative interpretations, Reference this passage creates an in-memory excerpt pointing to unchanged text. Source anchor is illustrative exact quote/UTF-16 position; no real document importer, PDF/HTML adapter, cryptographic identity or immutable storage. Existing group example preserved. Library → ContextCanon GUI shows the actual draft GUI source and architecture from plans/vision-contexts/gui; no compiled or accepted package. Full ContextCanon self-hosting fixture remains #156. JS syntax + DOM-stub flow checks passed; browser smoke extended, actual browser verification pending.

## Seventh owner review (2026-12-07)

Owner completed Phase 1 review on 2026-12-07; no final architecture approval. Phase 2 self-hosting first slice now available in Library → ContextCanon Framework Development. Accepted package evidence at `5224bc17636c59209a23d62147bd1197baf2a9fd`, research documents at `2a5f849471bf56f4d38cc26f2a98ac5b50f8ea2f`, actual Issues #143/#144/#149/#151–156. Distinguish actual GitHub state from readiness; parent/dependency design links are proposed, not external truth. Gateway Topic routes to Framework Development, whose two accepted Parents are verified against frozen manifests. GUI is a draft, other responsibilities remain design areas pending owner review. Quiet information disclosure replaces question marks in status help. Dedicated previous-head browser smoke green; new-head browser verification pending. No production changes, publication, migration or merge.

Open **Library → ContextCanon Framework Development**; the overview shows real Issues, design areas, current research PLAN/STATE and architecture documents, accepted Parents and local Topics/Rules. Gateway still has its original historical PLAN/STATE; the Framework view links the newer frozen research documents. Topic resource bodies are not all embedded; links address the exact accepted paths. The GUI candidate has #154 and a proposed inactive Parent. Existing Dispatcher tour and earlier index/ux entries remain. Status disclosure uses a small neutral information icon with keyboard support and stronger status text. [Fixture evidence](../../plans/issue-156-self-hosting-fixture.md). Previous preview available at `2a5f849471bf56f4d38cc26f2a98ac5b50f8ea2f`. New checks must be read at exact head.

## Final owner vision review (2026-12-09)

Owner accepts the latest preview; Library, self-hosting overview, existing GUI rules and quieter status information meet the vision. No further demo functionality required. Production requirements: optional plain-language Rule explanation separate from normative statement/Why; independent All loaded Contexts / Current Context scope and composable lenses, cross-Context Issue/Decision search, Raw Nodes and Raw Edges. Professor deferred. Frozen demo still cannot search all loaded library objects or fully model self-hosting history/handoffs. The GUI candidate has been renamed outside legacy Node discovery; the demo retains its reviewed snapshot. See [consolidated architecture](../../plans/issue-144-architecture.md). #147 and #148 evidence integrated in #150. Actual CI remains the merge gate.
