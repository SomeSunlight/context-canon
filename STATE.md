# Current State

## Current focus — MVR Incremental Track (ACTIVE, 2026-12-09)

Accepted main is `0eaaa94366105c2612a75a3036026abdc9945d25` (owner squash of #150). All three exact-head PR workflows passed at `a8b39b3ec7b54767c8910ff71275d4bf56c157c7`. #147 and #148 closed unmerged; original research heads `7258e5f9be3f347e5133d1eb1505fcd2a24afdf3` and `ffbb7d81ef6b6cb511f2b0343e4dffabe66281d7` remain provenance. Historical preview failures below are superseded by the green final head.

Owner explicitly approved the consolidated architecture, full MVR scope, Q1–Q4, headless reconciliation §5A and project-local Incremental Track. Active review branch: `integration/144-mvr`; [PLAN](PLAN.md) owns the execution checklist and exit gate. I0 real corpus qualification completed: [contract and evidence](plans/issue-144-mvr-corpus.md). All four accepted projects compile byte-exactly with the pinned legacy compiler (19 Nodes, 169 verified packages); #158 remains an expected unpublished drift case. Strict frozen report assertions passed in CI 48349015541. I1 local Snapshot Engine and exact Context package adapter implemented; [first vertical proof](plans/issue-144-snapshot-engine.md) green at `51b92cc` (211 historical/current package locations, 456 unique objects; Linux and Windows storage tests). Typed YAML authority, deterministic conversion and independent compilation proved at `7a4f567c` ([CI 48362259568](https://github.com/SomeSunlight/context-canon/actions/runs/48362259568)): 25 Nodes across four accepted projects and #158, exact oracle comparison after removing legacy authoring files, direct edit and disposable byte-exact rollback. Four focused tests include strict YAML, inherited override/remove, Resources, retained accepted local Parent without reading generated Child manifest, and no implicit fallback. I1 second slice green at `7f308e3` ([CI 48363037213](https://github.com/SomeSunlight/context-canon/actions/runs/48363037213)): consumer-scoped sealed package resolver integrated, no legacy compiler package lookup in proof, read-only Markdown projection round-tripped for all 25 Nodes and ignored when invalid, six focused tests. Legacy package carrier directories remain for byte-identical rendering of historical link locations. I1 completed at `76a5a87` ([CI 48372156896](https://github.com/SomeSunlight/context-canon/actions/runs/48372156896)): durable conversion receipt, explicit activation marker, reopened bounded typed workspace, sealed consumer registrations and presentation permutations, revision-checked/direct edits and interrupted activation/rollback; all 25 Nodes reproduce frozen oracle after legacy source removal, all 211 package locations verified, 13 typed tests green Linux/Windows. Initial always-sealed comparison exposed canonical manifest Topic target sorting versus live authored order; retained validated permutations without changing exact historical bytes or oracle. No live migration. I2 active. Generic Dependency Core implemented and six focused graph tests passed on Linux/Windows at `647fe55` ([CI 48373080520](https://github.com/SomeSunlight/context-canon/actions/runs/48373080520)); all I1 focused tests and 25-node real parity repeated green. Stable percent-encoded logical/occurrence addresses, separate endpoint baselines, explicit scope and availability, indexed deterministic BFS, parallel edges/cycles, bounded scans, ambiguity and truncation. I2 Context adapter and shared read API/CLI verified at `22f428a` ([CI 48376170153](https://github.com/SomeSunlight/context-canon/actions/runs/48376170153)): five additional focused tests green Linux/Windows, all I1/Dependency Core tests green; 25 current Nodes, 1,400 graph occurrences and 1,381 edges across five frozen cases, exact scoped identities and accepted bindings, repeatability, distinct baseline/candidate observations and explicit unknown coverage. CLI `contextcanon graph` uses shared API and manifest-authorized active disposable workspaces, progress on stderr. [I2 contract](plans/issue-144-dependency-core.md). Next: shared revision-checked domain mutations, reviewed acceptance/exception/update, readable aliases and stable Topic-target addresses, resource/legacy/onboarding seams. No live migration; full general CI/merge gate still required. Draft PR #159 is the integration vehicle. #146 remains a separate reusable workflow proposal. #157 / draft #158 remain unpublished and must not propagate to consumers. #143 and #151–155 remain implementation references; #144 is the umbrella for MVR. Existing manual PLAN/STATE remain authoritative until explicit cutover.

Direct Git checkout in this chat runtime is unavailable (DNS/network); GitHub connector writes are possible. Actual repository verification needs isolated GitHub CI or a separate authorized checkout. No live migration, consumer writes, release, publication or automatic merge.

## Historical research closure and architecture review (2026-12-09)

**Latest owner decision:** Q1–Q4 explicitly accepted. Owner asks how change management remains current with GUI closed or only some Nodes loaded. Proposed [headless reconciliation contract §5A](plans/issue-144-architecture.md#5a-headless-reconciliation-independent-of-the-gui-owner-question-proposed-operational-contract): processing scope independent of personal GUI scope; shared headless cycle, local observation and explicit remote refresh, optional scheduler, durable findings and consistent GUI/CLI/Markdown projections; accepted Context unchanged until explicit acceptance. Unknown coverage and freshness explicit. No mandatory daemon or GUI dependency, no implied universal remote freshness or automatic publication. Add GUI-closed and partial-workspace regression to #158. Architecture choices accepted; operational refinement and implementation start remain distinct. At exact head `a5d6ed245f253ab65d703d37ecf08bc44c0d0b92` [Vision CI](https://github.com/SomeSunlight/context-canon/actions/runs/48337617130) and [repository CI](https://github.com/SomeSunlight/context-canon/actions/runs/48337617176) passed. [Older trial CI](https://github.com/SomeSunlight/context-canon/actions/runs/48337617157) reached the form but timed out on a hidden ARIA virtualized option; correct locator to actual visible option, retain full test and verification. No merge until new exact head green.

Owner accepts final Vision Preview at `d2a283abf7cac21bce56fe1a28c5e18618fa257e` as sufficient and requests research integration into main; subsequent Q1–Q4 approval recorded above; no implementation started. Latest exact-head [Vision CI passed](https://github.com/SomeSunlight/context-canon/actions/runs/47925001400); older trial locator and legacy generated drift failures identified. Mechanical corrections authored: selected Context-specific Add rule locator and unpublished GUI candidate filename outside legacy discovery (root drift was its extra version-store inventory); preserve legacy checks, no generated package changes. Combine #147/#148/#150 research in #150; #148's priority/practitioner documents and expanded glossary copied intact with current-status notes, PLAN/STATE overlap reconciled via this closure and original branch history. Combined #150 retargeted to main; no merge until full exact-head CI. See [consolidated architecture](plans/issue-144-architecture.md), four questions and Incremental Track programme. #158 stays unaccepted, sample #157 for real GUI/CLI change regression. #146 reusable Incremental Track is still an open issue; current accepted rule set has Fast Track. Further demo functionality, Professor and detailed corpus qualification deferred; real project parity and bounded management breadth are MVR gates. Preserve Copilot and ordinary human chat first-class, private GitHub Local pilot. No production writes, new package publication, migration or automatic implementation.

## Historical Vision Preview — #149 (2026-12-07; owner accepted 2026-12-09)

**Seventh owner review:** Owner completed Phase 1 review on 2026-12-07; no final architecture approval. Phase 2 self-hosting first slice now available in Library → ContextCanon Framework Development. Accepted package evidence at `5224bc17636c59209a23d62147bd1197baf2a9fd`, research documents at `2a5f849471bf56f4d38cc26f2a98ac5b50f8ea2f`, actual Issues #143/#144/#149/#151–156. Distinguish actual GitHub state from readiness; parent/dependency design links are proposed, not external truth. Gateway Topic routes to Framework Development, whose two accepted Parents are verified against frozen manifests. GUI is a draft, other responsibilities remain design areas pending owner review. Quiet information disclosure replaces question marks in status help. Dedicated previous-head browser smoke green; new-head browser verification pending. No production changes, publication, migration or merge. See [self-hosting evidence](plans/issue-156-self-hosting-fixture.md). Connector-side syntax and DOM-stub smoke passed on the integration commit: 884 objects, 503 edges, no missing endpoints; two accepted Framework Parent bindings. Earlier technology-trial and repository drift checks remain unresolved.

Sixth review: status-adjacent help with process paths, definitions, dynamic prerequisites and machine-readable guidance; Sources lens with illustrative chat/security originals, passages, excerpts and independent interpretations; session marking leaves originals unchanged. Draft GUI Context + architecture in plans/vision-contexts/gui, visible in Library; no published Context. #154 GUI, #155 guidance, #156 self-hosting opened; #143 reused. DOM-stub flow checks passed (663 objects, 363 edges); actual browser CI not verified. Architecture overview updated; self-hosting full fixture next. No production changes.

Fifth review: remove simulated browser chrome and Last visited, native fragment routes for single-object/Library navigation, dedicated Library with session-only Workspace selection and source registrations, plain-language relationships. Unknown paths/URLs not scanned; no persistent workspace, imports or production edits. JS/stub route and membership tests passed; real browser verification pending.

Fourth review: browser address bar, Library, History and Favorites; read-only bundled real library and Gateway snapshots, including Gateway PLAN/STATE. Browsing does not adopt or update imports. Architecture overview records resolver and shared API/CLI/optional MCP direction. Static preview, no actual arbitrary URL/path resolution. JS/DOM-stub checks passed; browser test pending.

Third owner review: user-first document hierarchy, browser-like navigation, accepted/proposed/diff, local log vs consumer updates, human Issue vs optional Agent ticket, Plan/State/Archive views, decision requester/context and learning follow-up Issue. Architecture overview records pinned Bearly source check and exact outstanding work-model semantics. Preview only; no actual runtime, external sync or production writes.

Second review: harness independence, inspectability, scale without copying and shared issue authority recorded in [architecture overview §0](plans/issue-144-architecture-overview.md). Preview updated with one Overview, inherited before local rules, Issues/Plans/Decisions, linked info vs file text, affected-object warning, linked-file filter, recent session changes, invented chat excerpts/interpretations and bounded link tracing. No production implementation; exact authority and distribution semantics remain open.

First owner review: conceptual direction confirmed, ease of use now primary risk. Preview starts in one focused context (LD), full graph remains available; small relation navigator, stronger indentation, Overview first, Rules separate from Knowledge, clearer labels/icons, core working documents always visible in LD, inherited rules by origin, draft-only local override and search reveal. Real rules and frozen dataset untouched. See vision README for limitations and follow-up questions. JS/DOM-stub checks passed; browser smoke expanded, actual CI pending. No merge, migration or production change.

Isolated review branch `research/149-vision-preview` stacked on #147 exact `7258e5f9be3f347e5133d1eb1505fcd2a24afdf3`, informed by #148 exact `ffbb7d81ef6b6cb511f2b0343e4dffabe66281d7`. Both prior branches and production remain unchanged. Open [vision.html](trials/issue-144/vision.html) directly in a local browser; [walkthrough, coverage, checks and open questions](trials/issue-144/vision-README.md). Source fixture uses Llama_Dispatcher `9b3ede3ce209f81d72c5db16b798add6424eefde`: 5 Contexts, 40 Rules, 4 Topics/Resources, three complete local sources and exact known pins. DW standalone source unavailable in fixture. All operational states are simulated. Shared graph with composable lenses, explicit import/diamond proposal, local draft, task readiness, decision, brief, result, independent review and lesson promotion. JS syntax and 12 DOM-stub checks passed, not a real browser test. Dedicated CI and local smoke added; browser/clipboard/layout not yet verified. No dependencies or build required for preview itself. Existing trial and UX entries preserved; no production implementation, migration, execution or merge. Next: owner exploration, review evidence, then consolidate the thematic architecture under #144. See active PLAN.

## Historical UX vision trial — #144 (2026-12-02)

Accepted main remains `5224bc17636c59209a23d62147bd1197baf2a9fd` (#145); #142 research squash `4930c23c678dbd768bc1d647c0202add62b80bf2`. Review branch `research/144-technology-trial`, draft [#147](https://github.com/SomeSunlight/context-canon/pull/147). Technical slice is implemented and both exact-head CI runs green at `98d4d5bf6c5eb25fe37b18d74c0abde890eefb8e`. Owner launched it locally, resolved DW#17 and accepts the technology direction provisionally, not the UI or production architecture. Owner now prioritizes **UX vision before final architecture sign-off**, with a second disposable prototype using high-level standard components and actual Dispatcher examples. Read [UX brief](plans/issue-144-ux-trial.md), [working glossary](plans/issue-144-glossary.md), active PLAN, then [overview](plans/issue-144-architecture-overview.md) and historical study as needed. Existing UI and technical evidence remain available. The second UX sketch is committed at /ux.html; see trial README. Standard Ant Design components; real source-derived fixture and simulated states, no real writes. Build/browser verification pending. The owner review is about the coarse interaction, not feature completeness. No productive migration, new engine, merge or Incremental Track. Final architecture review follows owner UX review, not the other way around.

## Target architecture — delivery strategy agreed; human addresses proposed (2026-12-01)

**Reading order:** [illustrated architecture overview](plans/issue-144-architecture-overview.md) -> [technology trial brief](plans/issue-144-technology-trial.md) -> detailed chronological [research record](plans/issue-144-target-architecture.md) on demand. Final architecture review consolidates thematic decisions rather than appending another long history section. PR #142 is prepared as isolated storage research evidence, with its old PLAN/STATE entries archived separately; no production storage decision. Recommended owner squash order: #142 research evidence, then #145 current direction, after each applicable exact-head gate. Reconcile actual merges at the next session; no merge is claimed here.

Owner reviewed and approved the further course. Current design checkpoint: [sections 0D and 0E](plans/issue-144-target-architecture.md#0d-core-first-ux-and-owner-approved-delivery-strategy-2026-12-01) supersede incompatible earlier sequencing and planning assumptions. ContextCanon Light is the independently useful core, with optional change tracking/governance and independent presentation perspectives. Existing accepted behavior must survive the MVR. Proposed local Python/FastAPI + React/TypeScript UI, typed Application API, direct Hdez and CLI/JSON; validate technology and ergonomic assumptions before committing. Conventional trial -> architecture review -> owner-approved Incremental Track -> conventional RC/pilot. Internal increments are not intermediate product releases; automated source/effective and behavioral parity reduces owner testing. New comprehensive management features are not all MVR requirements.

PLAN/STATE remain authoritative manual recovery surfaces during the transition; later optional generated views of structured change intents, actions, decisions and evidence, with no parallel authority. Proactive intents link to local concretizations and aggregate progress without normative propagation. [#146](https://github.com/SomeSunlight/context-canon/issues/146) tracks general Incremental Track and authority-neutral workflow guidance separately, not an already published Development Workflow change.

New owner UX requirement: stable short human addresses for rules and other objects with local numbering and scoped import aliases, resolved to canonical identities; preserve legacy identities and revisions. Section 0E is a candidate design; exact syntax/namespace and concurrent allocation to be validated. Include future questions/decisions/FAQ without requiring them now. No runtime, source-format, library publication, prototype, migration, deletion or merge performed. Next: owner squash of documentation-only [#145](https://github.com/SomeSunlight/context-canon/pull/145) after required exact-head verification; then actual merged-baseline checkpoint and separate trial authorization. #144 remains open.

## Target architecture — earlier decisions (2026-11-24 to 2026-11-29; see current checkpoint above)

Accepted main is `5e872f417a3a390dbd0b701506150dd8bcbef6c8`, including the owner's #140 squash. The pre-merge Priority A handoff below is historical. #139 is closed; #134 remains open, with separate closure verification outstanding. Research Draft #142 is unmerged and its experimental results are not production behavior.

Documentation-only branch `research/144-target-architecture`: [architecture and migration proposal](plans/issue-144-target-architecture.md), active PLAN section, [#144 research checkpoint](https://github.com/SomeSunlight/context-canon/issues/144#issuecomment-7145256638). The recommendation is a shared typed relationship/revision/checkpoint engine at the existing compiler model boundary, sparse file/folder relations, existing v4 publication initially unchanged, separate derived status and storage. Strict legacy acceptance remains until #121 explicitly decides otherwise. Preserve exact historical bytes and the full twelve-step onboarding, including active-run compatibility. No schema, runtime, storage representation or migration is approved. Static inspection only; new tests and prototypes not executed. Stop at owner decision before starting any implementation or migration. No automatic merge.

Owner refinement (same day): the preferred research direction is now a new rebuildable engine consuming decentralized Hdez and one current valid contract per relationship/aggregate, not a persistent library of all intermediate versions. Git retains history, subject to exact legacy recovery proof. One-time project conversion replaces permanent dual-runtime complexity; owner reports no active onboarding, so no intermediate-run migration is required for this transition. Preserve fresh onboarding functionality. See section 0 of the architecture study; it supersedes incompatible earlier recommendations. Acceptance vs final validation remains to be clarified; no productive change or prototype authorized yet.

Further owner refinement: the initial vertical proof now includes the full Hdez authoring round trip. Humans edit Hdez directly; LLMs and later HTML/onboarding use a small validated write interface to the same files. Engine reload/build consumes current Hdez regardless of editor. Rule edits, candidate-bound review decisions, revision-bound validation evidence, State/Plan and authorized contract replacement must be demonstrated. No second authority, mandatory server or file watcher. CLI/JSON first is a proposed prototype choice, not a final interface decision.

Owner decision (2026-11-28): approve internal boundaries Snapshot Engine / Dependency Core / ContextCanon / optional Artifact Tracker, one repository first. Section 0A supersedes conflicting older recommendations. YAML Hdez with separate sealed objects is preferred but not a finalized format. Essential owner acceptance test: regenerate approximately equivalent legacy CONTEXT.src.md from Hdez across several actual projects for manual review, AND preserve effective CONTEXT.md and behavior; legacy source projection is not a second authoring authority. Retire legacy runtime only after parity, change resolution, onboarding, rollback and explicit owner approval. Section 0B records a new unresolved change-management research gate and preliminary external precedents; candidate grouped work packages and evidence-based closure are proposals, not accepted schema or process. No code, tests, actual migration, legacy deletion or merge performed. Stop before prototype until owner authorizes.

Owner decision (2026-11-29): basic architecture including deterministic Change Management/Reconciliation Engine is agreed; section 0C supersedes incompatible earlier proposals. Engine must not need or automatically dispatch LLMs. Deterministically detect/reduce/group/prioritize findings, present a shared progressively disclosed human/lead-agent overview, support explicit scoped investigation and coordinated parallel cases, record revision-bound compliance/evidence and derive completion. Next owner gate is UX-first research on low-admin authoring, multi-level baseline exchange and upstream status, optional artifact dependency tracking, decisions, validation and parallel work. Prefer Git-friendly files and reuse Issue/PLAN/STATE; no mandatory server/database or exhaustive modeling. YAML/sealed objects remain candidates; detailed policies, UI technology, protocol, workflow/schema and missing module assessment remain open. No implementation, tests, migration, legacy deletion or merge performed.

## Priority A handoff — local Parent propagation accepted for owner squash (2026-11-23)

**Proposed, not merged:** [PR #140](https://github.com/SomeSunlight/context-canon/pull/140), branch `fix/139-local-parent-propagation`, based on accepted `main` `359f7efe6b02d59b75d3c7e5ffedfa7ed9c9c99c` (#137 owner's squash). The owner is content to accept the focused correctness repair using automated and real-graph verification rather than repeating a difficult manual test within ContextCanon's own self-hosted graph. **Only the owner performs the squash-merge**; no automatic merge has occurred.

The final verified **code+documentation head before this closure checkpoint** was `aed97dc9a0e96ff9952a57392dc5c6afb51b967b`: [Actions #45220263243](https://github.com/SomeSunlight/context-canon/actions/runs/45220263243) passed 509 Linux tests, 119 Windows tests, a full disposable real six-Node Resource-edit-and-propagate replay, and zero generated drift (four normative Parent edges current). This handoff documentation update creates a new commit and must pass its own exact-head CI before the squash.

The fix resolves out-of-date unpinned local semantic Parent imports against the Child's **previously verified published package binding**, loads only the exact retained immutable Parent, and separately compiles the live Parent for review. Existing explicit Parent acceptance/decline, multi-generation partial resume, stale-receipt rejection, exact pinned versions and offline guarantees remain. The real replay uncovered and fixed a second Source-pin bug: a marker in the *next adjacent Source import* must never be matched to the preceding Source. `build --all` now reports an outstanding normative Parent change with exit status 1 rather than silently claiming the graph is current. External pinned imports are not relaxed. No manual Source version editing or change to onboarding's tested user-visible behavior is required.

**Priority A is implemented and verified, awaiting only the owner squash.** After merging, checkpoint the actual squash SHA in `STATE.md`, then close [#134](https://github.com/SomeSunlight/context-canon/issues/134) and settle the joint coordination [#139](https://github.com/SomeSunlight/context-canon/issues/139) without losing the open storage investigation. If a real operating regression reappears, capture a minimal reproducible case and reopen a focused bug rather than presuming this CI means permanent correctness.

**Priority B remains unsolved, intentionally separate.** [The physical measurement](plans/issue-139-amplification.md) shows #137 at 82 changed files (+9,198/-101 lines), 54 new historical package files; the real A replay changed an existing Resource, producing 77 files (+8,813/-96 lines) and the same 54 historical files. These are *not* paired identical workloads and do **not** show reduced storage amplification. A new representation would require a rigorous legacy/offline/Git/Windows compatibility design; it is explicitly deferred to [#141](https://github.com/SomeSunlight/context-canon/issues/141), coordinated with [#135](https://github.com/SomeSunlight/context-canon/issues/135). The normative tree's repeated approval cost and possible future governance/classification changes belong to [#121](https://github.com/SomeSunlight/context-canon/issues/121), **not** to this PR.

## Git line-ending guidance (#112) — 2026-10-08

Accepted main is the owner's #114 squash at `25553e6`; the earlier open-#114 wording below is historical. Branch `agent/issue-112-eol-guidance` contributes documentation to open #112. Current code binds frozen Evidence and package Resources to exact SHA-256 and byte sizes; changing only EOL still changes that identity. Source Markdown parsing tolerates ordinary EOL variants, but generated output checks remain byte-exact and pending reviews may bind raw source bytes. General EOL-safe publication/transport remains unresolved in #112. Scope/checkpoints are in PLAN; no runtime or accepted-package rewrite is authorized by this block.

The README summary and detailed bidirectional migration guide are review-ready. Temporary LF/CRLF/mixed Evidence/package experiments, 18 Git-policy combinations and 54 real complete-package loads pass; 69 relevant existing regressions and repository links pass. All six self-hosted Nodes have zero generated drift and all four normative edges are current. Runtime, generated packages, accepted identities and repository Git settings are unchanged. Publication/hosted proof and owner review belong in the PR; no merge is authorized.

## Complete source authoring usability (#115 / #89) — 2026-10-08

The owner clarifies that the original task was broader than Resource Why: source-only format help, Imports first, trailing IDs/provenance, a format guide and links, actionable diagnostics and automatic build migration of existing Nodes. Expand open #114 on its existing branch; the green Why-only snapshot is `3a505f9f7de6226fa2ec213b910cec617c4db9a0`. Main remains the #111 squash baseline. The owner explicitly authorizes narrow authoring-source writes during build; check remains read-only. See the active PLAN block. No merge is authorized; Topic inheritance visibility remains deferred.

The full authoring change is implemented. Build stages and validates all selected sources before replacing any; it preserves existing IDs/import pins and frozen packages, allocates genuinely missing new-entry IDs once, maintains source-only format help and an offline guide, places Imports first and trails State/Plan placement identity. Onboarding uses the same formatter. Diagnostics include the original unchanged file/line, expected syntax and both local/full documentation. Hidden comment examples are excluded from semantic parsing and Markdown Resource/link discovery.

All 475 deterministic/repository-consistency tests pass, including 22 source-authoring regressions and updated onboarding preview/publication/recovery contracts. Installed-wheel offline migration, ID allocation, guide loading and check also pass. All six self-hosted sources are migrated; repeated build changes nothing, all six Nodes have zero drift and all four normative edges are current. Gateway and Framework Development are `0.3.24-draft`; Foundation is `0.2.6-draft`, with its explicit local development import advanced and previous immutable publications retained. Executable release remains 0.10.0 with checkout provenance. Implementation checkpoint is `2ef067d`; final publication/exact-head Linux/Windows evidence and review status belong in #114, without a status-only commit invalidating the tested head. No merge is authorized.

The first expanded hosted head `dbe29e2` passes the complete Linux/full-suite/self-host gate. Native Windows ran 104 tests and exposed three new-fixture failures caused by comparing the temporary RUNNER~1 alias with the resolved runneradmin path; two intended failure injections therefore did not fire. Resolve the fixture repository once, keeping actual migration/package behavior unchanged, and repeat hosted proof on the corrected exact head. Final evidence remains live in #114.

## Accepted Phase 2; Resource notes review (#113) — 2026-10-08

The owner squash-merged #111 into main as `d0a9db3d3b0d1cc1dfce32caadf2a52b1eb5ae80`. Phase 2 is accepted; the preceding migration/path owner-test boundary still applies and fresh onboarding remains deferred to the next adoption. Earlier pre-merge entries below are historical.

New bounded work on `agent/issue-113-resource-notes` adds optional indented `Why:` text below Resource targets, including the owner's VALID/OBSOLETE explanations, without interpreting those words as status or changing Required/Optional semantics. See the active checklist in PLAN.md. Topic inheritance changes remain deferred; no merge is authorized for #113.

The owner authorized finalization on 2026-10-08. Foundation is regenerated at `0.2.5-draft`, Framework Development at `0.3.23-draft`, its explicit local Foundation import is advanced, and both previous immutable publications are retained. All 451 deterministic/repository-consistency tests pass, including seven Resource-Why regressions; all six Nodes have zero generated drift, all four normative edges are current and diff hygiene is clean. The previous review-stage documentation-copy drift is resolved. Before guide edits, existing unannotated packages also retained zero drift. Exact-head hosted Linux/Windows results and PR readiness are live metadata in #114; no merge is authorized. Release remains 0.10.0 with checkout provenance.

## Phase-2 owner acceptance — 2026-10-06

The owner confirms that real onboarding migration now succeeds, the resulting layout is orderly, and no long paths remain in the tested project. Its onboarding was already completed; a fresh end-to-end onboarding has not been performed against Phase 2. The owner accepts the implementation for main on the migration/path result and existing regression coverage, explicitly deferring new onboarding validation to the next real adoption. Any later bugs should be tracked as new Issues.

The accepted product candidate `3dd078d3e0e896d87a7c300602e221587ebdd7db` passes hosted Linux (444 tests, zero generated drift for six Nodes and all four normative edges current) and native Windows (82 tests). This closure changes only planning documents; executable behavior, release version and immutable packages remain unchanged. PR #111 targets accepted main `dc20fdb86980d5b6adb801d299a4610e0a297ae3` and is being finalized for the owner's squash merge. Fresh exact-head CI/readiness live in the PR. Keep #107 open until the merge closes it; record the actual squash commit in the next accepted-baseline checkpoint. No merge on the owner's behalf is requested.

The correction/checkpoint sections below are historical evidence. Their earlier owner-test/merge restrictions are superseded by this explicit owner acceptance.

## Owner-test correction — unbound IDE metadata (2026-10-06)

The owner identified the STEP-04 extras as six JetBrains `.idea/` files, including its own `.gitignore`, and requested normal IDE metadata tolerance. Existing handoff PLAN already says post-preparation `.idea/`/`.vscode/` is not Evidence; the migration guard was inconsistent with that boundary. Git standard ignores already apply to untracked inventory files. They cannot determine migration ownership because authoritative managed workspaces/runs are Git-ignored too.

Migration now leaves unbound `.idea/`/`.vscode/` namespaces at workspace/task roots in place, does not read/copy/hash/retire their files, and reports their existing locations in `preserved_tool_metadata`. Metadata may change or appear during package installation, copy or retirement recovery. Empty metadata directories and their required ancestors are retained. Declared Evidence inside either namespace still undergoes its ordinary SHA/size checks and exact relocation. Immutable packages, bound control/Parent/result files, ownership markers and other unknown content retain their existing verification/refusal behavior; no general Git-ignore bypass or receipt schema change is introduced.

All 32 migration tests and all 444 deterministic tests pass, including root/subtree and STEP 04/08, unbound-file read prevention, existing destination metadata, interrupted install/copy/retirement with IDE edits/new files, explicit metadata-path Evidence tampering and arbitrary Git-ignored-file refusal. Hosted `06adaed` also passes 444 Linux and 82 native Windows tests. Its generated-output gate exposed stale copies of the updated packaged owner test guide; Gateway is now regenerated at `0.3.23-draft` and Framework Development at `0.3.22-draft`, with both previous immutable versions retained. The complete local gate passes again: 444 tests, zero drift for all six Nodes and all four normative edges current. Fresh exact-head hosted proof belongs in Draft #111. Next owner action after publication: update the editable code checkout and retry the original migration preview/apply without moving IDE files. #107 stays open and #111 stays Draft; no merge is authorized.

## Earlier owner-test finding — handoff file diagnostics (2026-10-06)

After updating the tool, the owner ran migration in Itop and reached `unknown/missing handoff files`. That message identifies neither STEP 04/08 nor the task directory or offending files. Their names and cause are not known; do not infer another owner-copy problem or automatically accept/delete files.

The bounded correction reports sorted unknown and missing paths separately, with the selected STEP and handoff root. Refusal remains read-only for preview and apply. Unknown files must be reported if they are ContextCanon artifacts or preserved outside the task if unrelated; missing required inputs must be restored from the original ZIP/backup rather than regenerated using current project/Parent state. Keep the handoff and its RESULT.json. Existing frozen Evidence/Parent/instruction and ZIP checks are unchanged. The next owner action is to retry the preview with the diagnostic update and provide the concrete names before any historical compatibility decision.

All 28 migration tests and the full 440-test deterministic suite pass for this bounded diagnostic correction. Root/subtree and STEP 04/08 regressions verify unknown/missing/mixed-file refusal in preview/apply with unchanged bytes/directories and no receipt, plus exact RESULT.json preservation during successful migration. Six self-hosted Nodes have zero generated drift and all four normative edges are current. The preceding Catalog recovery candidate passed 438 Linux tests and 76 native Windows tests on `0ae7bda2c8f1cc36bd46b544678960b617b7bd64`; fresh exact-head hosted evidence for this correction belongs in Draft #111. #107 remains open; no Phase-2 merge is authorized.

## Owner-test correction — exact legacy Catalog recovery (2026-10-06)

The owner's migration passed the workspace guard after removing three obsolete anonymized exchange copies, then reached the original Foundation authoring directory. The fallback wrongly rejected authoring files as immutable-store extras and omitted existing Git-history recovery for legacy review states that bind identity without complete frozen Catalog bytes.

Migration now prefers strict snapshot/consumer/provider retained packages. A missing legacy freeze reuses a read-only Git-history reader with the same package semantic/file/digest validator as normal filesystem loading. It reconstructs only the full accepted Node/version/normalized/package binding, keeps provenance exact, and writes nothing into either repository during preview. The current provider checkout is never switched/rebuilt; a live authoring fallback copies only manifest artifacts and requires the exact accepted binding and clean artifact provenance. Strict isolated-store foreign-file checks remain intact. Unrecoverable old bytes/provenance produce a named historical-package diagnostic rather than substituting the newer provider.

Native Windows exposed a real legacy transport case: Git can store LF while the manifest binds original CRLF Resource bytes. Historical recovery restores that one conversion only when both full SHA-256 and byte length prove the original artifact, then passes the complete package/binding validator. It does not normalize new packages or weaken corruption checks. A reproducible Git-autocrlf regression exercises read-only preview, exact bytes, unchanged review identity and publication with removed providers. UTF-8 and Windows path-alias assumptions in tests are corrected too.

All 26 migration regressions and the full 438-test deterministic suite pass, including live authoring, advanced/removed providers, retained provider history, corrupt/unavailable Git data, partial immutable install/retirement retry, canonical Parent/Reference publication and exact legacy-v0 review preservation. A dedicated in-memory validator regression and the pre-existing ordinary Git-recovery regression are included in the native Windows gate. There is zero generated drift for six Nodes and all four normative edges are current. Exact-head hosted evidence belongs in Draft PR #111. Next owner action: update the editable code checkout and retry the same original preview/apply; no provider downgrade or STEP-07 re-acceptance is needed. Accepted main remains the PR #108 squash baseline; #111 stays Draft and #107 stays open.

## Earlier owner-test finding — migration workspace diagnostics (2026-10-06)

The owner's legacy snapshot reaches the workspace ownership check successfully, but unrecognized top-level files/directories block migration. The former error named only the workspace, so changing `--snapshot` appeared to be a possible remedy. The correction now lists sorted concrete blockers (directories have `/`), confirms the successful snapshot binding and unchanged state, and distinguishes reporting unsupported ContextCanon names from preserving unrelated files outside the workspace. Ownership/refusal behavior is unchanged; do not automatically claim, move or delete these entries.

A regression verifies root/subtree, preview/apply and default/explicit-snapshot refusal, including hidden IDE and empty directories, with byte/directory equality and no receipt creation. All 20 focused migration tests and the 431-test deterministic suite pass locally, with zero generated drift and all four normative edges current. Fresh exact-head hosted evidence is recorded in Draft #111. The owner subsequently identified three obsolete anonymized exchange copies and removed them; this guard now passes without a compatibility exception. The original baseline and completed implementation checkpoints below are historical. #107 stays open and no Phase-2 merge is authorized.

## Accepted Phase 1; Phase-2 owner test — 2026-10-06

The owner squash-merged PR #108 after green CI. Accepted `main` is `dc20fdb86980d5b6adb801d299a4610e0a297ae3`; its tree exactly matches the previous stacked Phase-1 head `9ec581121df2592a93f5b97b365b165cf7a6d3f8`. Draft PR #111 now targets main and integrates the accepted baseline while preserving the existing test branch's ancestry. This reconciliation changes planning status only; the executable and generated packages are identical to the green owner-test candidate `87eb536cd091187143a65ae4317ce3b1c335b247` (430 Linux tests, 67 native Windows tests, zero drift). Fresh exact-head CI evidence belongs in PR #111.

The owner has started the onboarding test. Existing editable checkouts can pull this update normally; an already running test does not need a tool update for this documentation/baseline checkpoint. #111 remains Draft, #107 remains open, and Phase-2 merge still requires explicit owner approval.

## Phase-2 owner-test candidate — 2026-10-06

Branch `agent/issue-107-onboarding-versions`, Draft PR #111, now implements new short root-scoped onboarding runs/workspaces/handoffs, shared exact reusable/enclosing-Parent packages, canonical preview/publication, resumable reset and explicit active-run migration. `onboard migrate` is read-only by default; `--apply` preserves frozen inputs, review bindings/human files, portable handoff/result/ZIP bytes and acceptance/journal recovery before narrow legacy retirement. Runtime activation is independent of removable migration receipts. Completed migration retries preserve later human edits.

The owner authorized completing the testable candidate on 2026-10-06. See the [operator test](plans/issue-107-onboarding-owner-test.md), [storage/migration guide](docs/onboarding-storage.md) and [active checklist](plans/issue-107-phase-2.md). New normal handoffs are root-scoped because the former workspace/handoff prefix could still exceed Windows limits for whole legacy Parent packages. Portable ZIPs retain readable STEP names.

Implementation and focused recovery/path tests are complete; all 430 deterministic tests, self-host zero drift for six Nodes, four current normative edges and diff hygiene pass locally and exact-head hosted Linux/native Windows evidence belongs in Draft PR #111. The previous checkpoint had 426 green Linux tests; final coverage also includes CRLF, frozen handoff/ZIP tampering, atomic activation failure/retry and old immutable-installation journals after wrapper retirement. Gateway is now 0.3.22-draft and Framework Development 0.3.21-draft.

The [owner test](plans/issue-107-onboarding-owner-test.md) is now in progress. PR #111 targets accepted main after the explicit Phase-1 squash merge; its new exact head must pass CI before any explicitly approved Phase-2 merge. No Phase-2 merge or automatic pruning is authorized.

## Phase-2 Fast Track implementation complete (#107)

The owner authorized starting Phase 2 on 2026-10-05 before Phase 1 was merged and completing the testable candidate on 2026-10-06. Implementation blocks A–D, operator docs, self-host regeneration and the initial exact-head gates are complete. Fast Track implementation is closed for owner review; the [Phase-2 plan](plans/issue-107-phase-2.md) is the recovery map. Continue with the owner's onboarding result and the live PR gate, not another feature block.

## Accepted shared Node versions — PR #108 (#107 Phase 1)

On 2026-10-05 the owner confirmed successful real Windows migration/history browsing, successfully reran propagation after #110, accepted Phase 1 and requested preparation for an owner-performed squash merge. The correction completes human summaries, move paths and technical identity rendering in guided propagation and Source updates without changing package identity, migration or acceptance. Two end-to-end regressions prove n/y pin safety, Parent/Reference behavior and offline build/check. All 396 deterministic tests and self-host build/check pass with no generated changes and all four Parent/Child relationships current. Correction head `63da510fad05607faa7b57fbe2f929b51c2887f5` passes Actions run [37362883992](https://github.com/SomeSunlight/context-canon/actions/runs/37362883992), including all 25 native Windows tests. The following documentation head `d66893304e0e0ec3e292487c45d62c6f79475f60` passed Windows in run [37363105058](https://github.com/SomeSunlight/context-canon/actions/runs/37363105058), but its Linux job was cancelled with no test steps/log available. The final exact-current-head gate subsequently passed; the owner squash-merged Phase 1 on 2026-10-06. Final evidence remains in the PR description. See [correction plan](plans/issue-110-resource-move-review.md). Earlier product-head checkpoints below are historical.


The owner-authorized Phase-1 Fast Track is complete and owner accepted on `agent/issue-107-shared-node-versions`, PR #108. Each consuming Git working tree keeps complete immutable versions once in `.context/versions/`; exact Parent/Reference pins stay per consumer. Normal publication retains previous/current history, normal scratch is consumer-scoped at the root, and package v4 binds full Resource origins while shortening generated namespaces/base paths. `versions list` and the generated index expose history; separate removable `storage_migration.py` provides preview/apply and verified interruption recovery without changing accepted meaning. See `docs/node-versions.md` and the PLAN recovery map.

Earlier product head `448d2c1488adf584130760a8c9db50b3a888a3ed` passes Actions run [37251101173](https://github.com/SomeSunlight/context-canon/actions/runs/37251101173): all 394 deterministic tests, Linux self-host zero drift/propagation health and 23 native Windows tests. Independent #109 recovery review found no Phase-1 implementation blocker; the owner's test and #110 correction now complete that review. Current Nodes: Gateway 0.3.20-draft; Framework Development 0.3.19-draft; Foundation 0.2.4-draft; Development Workflow 0.3.7-draft; GitHub 0.1.8-draft; GitHub Local 0.1.7-draft. Compiler format 0.8/package v4; executable release remains 0.10.0.

[PLAN.md](PLAN.md) is now a compact recovery index with linked Phase-1/Phase-2 detail and an unchanged archive of historical checkpoints (#109). Start the real internal-project pilot with the [owner-test sequence](plans/issue-107-owner-test.md): full return copy, read-only migration preview, relocation, compiler rebuild and separately reviewed provider updates. These are distinct checkpoints; old immutable package interiors do not change during relocation.

The accepted Phase-1 baseline is reconciled above. Phase-2 onboarding storage/workspace/reset migration is implemented and now being owner-tested. Legacy onboarding remains readable. The owner also found old Child-local `.context/parent-candidates/<full-digest>` trees: migration intentionally leaves review candidates readable, and their presence alone does not prove they are unreferenced. Record safe legacy-review cleanup as a follow-up; it is not a Phase-1 merge blocker. Automatic unused-version pruning remains deferred until retained package/review/onboarding/recovery references are accounted for. Generic reinitialization stays #106. Keep #107 open for Phase 2; close #109/#110 with the owner-approved merge.

## Accepted portable candidate stores (#103 / PR #105)

Draft PR #105 is complete on `agent/issue-103-portable-package-stores`, based on accepted PR #104. The Fast Track is closed for owner review; PLAN records the checklist and exact implementation verification. Source/Reference and Parent candidates share 16-character digest directory tokens with verified collision extension and legacy full-digest recovery. The full package digest remains identity. After successful durable package/pin publication, shared cleanup removes only the consumed candidate/provenance/receipt; failure preserves scratch and accepted packages remain available offline.

All four candidate/review stores receive explicit recursive managed Git ignores, including for existing projects at fetch/review. Onboarding migrates root-only rules in place to recursive workspace/snapshot rules; durable inventory state remains trackable at every local root. Candidate ignores remain after onboarding reset. Windows preflight checks final and staged package/output destinations before mutation: below 240 UTF-16 units is quiet, 240–259 warns and 260 or more stops by default. It reports tool-dependent failure modes, owned path contributions and the prefix reduction needed through whole-checkout relocation; explicit `CONTEXTCANON_ALLOW_LONG_PATHS=1` permits verified longer toolchains while retaining warnings.

The original candidate passed 378 deterministic tests and native Windows CI on final head `24bc091e0b989df650c1e648a0af3e69e8328a9d` (run `37222473607`). Real Windows owner testing then exposed a 251-unit accepted destination: rejecting at the conservative 240-unit headroom target blocked propagation. The correction uses that band as a warning, retaining the default 260-unit stop and opt-in. The exact 251-unit regression proves Parent acceptance/pin publication, scoped scratch cleanup and offline build/check. All 379 deterministic tests, self-host build/check, all four local Parent/Child health checks and diff hygiene pass. Correction implementation head `ba8839301283b562d5a641eb55db7a6382c146b5` passes GitHub Actions run `37233038203`, including Linux full-suite/self-host checks and all eight native Windows tests. The final PLAN/STATE closure changes no product/package behavior; final documentation-head CI is recorded on PR #105. Gateway and Framework Development are `0.3.18-draft`; executable release remains `0.10.0`. PR #105 was subsequently owner-tested and merged as the accepted baseline recorded above.

General reinitialization and optional copied-project identity remapping are separate Issue #106. A rebuild cannot shorten currently canonical full-digest accepted paths, and `.context/sources/` contains durable inputs rather than disposable generated state; Git preserves committed files only. The owner's requested future shortening of durable `sources` and packaged `references` locators, with authoritative identity retained and migration for existing projects, is Issue #107. Neither is implemented in #103.

## Accepted onboarding Parent / Reference (#99 Phase 2)

Merged PR #104 completes the same relationship model in onboarding. STEP 07 distinguishes existing enclosing Parents, additional Parents and References with explicit `[Parent]` / `[Reference]` Assignments. Exact packages and relationship kind are fixed input to STEP 08 v2; new placement proposals have no `source_reuses`. STEP 10 verifies its trace against STEP 07 and refuses a changed kind, target, package or rationale.

Every published import uses one canonical `Context Imports` section and managed block, with `ctx:source` and explicit `relationship=parent|reference`. Structural/enclosing Parents use that same authoring and compiler semantics. Publication supports several Parents, does not duplicate the enclosing Parent, preserves the relationship per target when one package is used differently at several Nodes, and is idempotent. References stay informational and do not propagate; Parents behave like manually authored canonical imports.

Reset from STEP 08 onward preserves the accepted STEP-07 state and frozen packages. Reset from STEP 07 rolls back publication and removes that review/state/Catalog so a new relationship may be chosen. Historical untyped STEP-07 state remains readable as Parent with its original review/package identity.

The completed candidate passes 360/360 deterministic tests, self-host `build --all .` and `check --all .`, all four local Parent/Child propagation-health checks and diff hygiene. Gateway and Framework Development packages are now `0.3.16-draft`; the executable release version remains `0.10.0` with Git runtime provenance. The owner accepted and merged PR #104; Issue #99 is closed. A real onboarding test is deliberately deferred to the next onboarding. Issue #103 is the next authorized development block; future chat interpretation remains out of scope.

## Accepted Fast Track — URL-safe Markdown links (#101)

Issue #101 was owner-tested and squash-merged in PR #102 at `8344731e645d3fc54bf492a225e6448a7de9698a`. Real-project testing confirmed that repository paths containing spaces are rendered with the intended URL-safe Markdown destinations. Real project Nodes may live in directories such as `01 F1` and `02 F2`; valid repository paths no longer need renaming merely to keep ContextCanon-generated Markdown portable.

The reusable Development Workflow now owns Rule `CCW-015`: repository-local Markdown destinations are a URL-safe presentation of real filesystem paths. The implementation uses one deterministic link contract in `links.py`: raw filesystem/ContextCanon locators remain semantic truth; generated local Markdown destinations percent-encode spaces and URI/Markdown-sensitive filename characters; ContextCanon decodes local Markdown targets exactly once before filesystem resolution.

That contract now covers Official Context Resource/Context-Node links, Context Import parsing/writing/normalization, Resource closure and generated Context bridges, onboarding Source/Parent publication, placement review/split-review destination links, source-audit control links, and the semantic placement instruction. The final writer audit found no remaining dynamic repository-local Markdown target outside the shared helper; remaining generated links use fixed ContextCanon-owned ASCII filenames or pure anchors.

Regression coverage uses actual names containing spaces, `#`, `%` and parentheses. It proves raw Context Imports still resolve, explicit normalization renders URL-safe destinations and is idempotent, encoded Markdown Resource closure resolves back to exact files, Official Context links are encoded, onboarding Parent links preserve raw semantic locators while rendering safely, already-safe paths stay unchanged, and external URLs are not rewritten.

Self-hosting follows the repository's established provider-first local-version pattern: Development Workflow was rebuilt to `0.3.6-draft`, then its explicit local Parent version was synchronized into Framework Development, GitHub and GitHub Local before those Nodes were rebuilt. Their resulting versions are `0.3.15-draft`, `0.1.7-draft`, and `0.1.6-draft`. This internal self-host wiring is distinct from normal user-project immutable Parent pins, which continue to use ordinary propagation review.

The deterministic suite passes 350/350 tests. The self-host refresh also passed `contextcanon check --all .` and `git diff --check`; the temporary refresh workflow is removed and the normal PR workflow is green. Owner testing additionally isolated a separate Windows path-length problem: deep materialized paths can make otherwise correctly encoded links unusable in some tools. That follow-up is tracked in #103 and does not block #101. PR #102 is accepted in `main`. PR #100 remains the accepted Parent/Reference baseline; #101 does not change those semantics.

## Accepted Fast Track — Parent / Reference Phase 1 (#99)

Draft PR #100 implements the first relationship-model simplification outside onboarding. The public semantic model is deliberately two-valued: **Parent** is normative semantic ancestry; **Reference** is direct informational Context whose Rules do not apply and whose relationship is not inherited by Children.

The implementation keeps one immutable package/provenance system rather than creating a second compiler path. Direct reusable import carriers now record `relationship=parent|reference`; legacy untyped Sources continue to mean Parent so accepted governance cannot silently weaken. A Node's local Official Context may expose direct Reference Topics/Resources in a visibly informational section, while its normative export contains only Parent/local effective Rules, Topics, removals and Resources. Parent propagation compares that normative export, so Reference-only or other local-only Parent-package changes do not fan out to Children.

Phase 1 deliberately retains `contextcanon source ...` as a compatibility package/discovery/update surface. `source list` exposes the semantic relationship, Reference updates reuse immutable candidate/review/accept infrastructure but remain local, and `source normalize --all .` provides the explicit non-semantic migration from every legacy Parent/Source authoring form to one visible `## Context Imports` representation with explicit `relationship=parent|reference`. Ordinary build/check remain non-mutating with respect to authored relationship semantics.

Package schema v3 and compiler format 0.7 make relationship kind explicit in machine state. Focused regressions cover Parent inheritance, unordered composition compatibility, Reference Rule isolation, non-transitivity into Children, legacy Parent/Source normalization, explicit Parent→Reference reclassification, package round-trip, Reference update review/acceptance, Reference-only propagation suppression, mixed Parent+Reference changes where only the normative Child effect is inherited, and the repository-health case where generated snapshots are individually clean but a Child still accepts an older normative Parent export.

The maintenance UX now has one shared read-only propagation-status calculation. `contextcanon propagate --status --all .` reports pending local normative Parent updates without mutating anything and returns exit code 1 when review is needed. Repository-wide `contextcanon check --all .` runs that same calculation after ordinary Node drift/version checks; a clean result therefore means both generated state is internally consistent and every local Parent/Child edge is normatively current. Single-Node `check` intentionally remains a Node-local consistency check.

Onboarding STEP 07 relationship selection is intentionally **not** part of PR #100. The existing onboarding semantics remain compatible; only package-v3 recognition was added to the existing recovery guard so Phase 1 does not break current onboarding state. Phase 2 remains a separate owner-tested follow-up after this compiler/maintenance model is accepted.

PR #100 was owner-approved and squash-merged to `main` as `b50f4e313a7ece010cbc2d94f143dab63dcbbe59`. The final implementation passes 346/346 deterministic tests. Real owner testing validated both Parent→Reference and Reference→Parent propagation, confirmed that downstream inherited Context disappears/reappears exactly as intended, and exposed two final correctness/UX improvements that are now covered: propagation explains the upstream relationship change before the large downstream Rule/Topic/Resource effect, and invalid relationship values such as `relationship=relation` fail immediately during build/check instead of silently removing an import. The repository-wide health gate reports all four self-hosted local Parent/Child relationships normatively current; generated output and patch hygiene are clean. Markdown-link destination encoding for paths with spaces/special characters is recorded separately as Issue #101 and is not part of #99.
## Fast Track implementation complete — subtree onboarding (#92, with #91)

A later project can live inside an already-onboarded Git repository without becoming a second Git repository. The implementation under review separates the **Git repository root** from the **onboarding project/scope root**: inventory, Evidence, workspace, materialized Nodes and reset stay inside the selected subtree, while repository-wide compilation and maintenance continue to use the outer Git root.

When that subtree sits inside an existing ContextCanon Node, the explicit subtree-onboarding action adopts the nearest enclosing Node as the new subtree root's semantic Parent. STEP 04 and STEP 08 receive its exact accepted effective Context; the isolated Semantic Handoff also carries the exact compiled Parent package and packaged Topic Resources as read-only inherited Context rather than subtree Evidence. Publication records an immutable Parent pin and installs the corresponding package in the Child. Ordinary filesystem nesting outside this explicit onboarding workflow still has no semantic Parent meaning.

Issue #91 is bundled because the same root/scope distinction affects operator diagnostics: broad `check --all` parse failures now identify the recursive scan root and explain that unrelated Nodes below it are included.

PR #93 was owner-approved and squash-merged to `main` as `86e08894a306386d15da71f134e0ab95a37c8316`. The real confidential corporate-project subtree onboarding has now completed successfully end-to-end and produced the intended inherited Context plus a dense reviewed project-specific Context. During that run, Catalog cleanliness was corrected to inspect only exact frozen package artifacts, STEP-10 progress/diagnostics were improved (#96/#97), and #98 prevented the enclosing semantic Parent from also being published as an ordinary Source. The current exact product candidate remains covered by the deterministic suite and repository-wide zero-drift verification.

The same successful owner run exposed a broader pre-existing relationship-model ambiguity rather than a subtree defect: ordinary Sources currently contribute normative effective Context much like Parents. Issue #99 records the post-merge architecture direction **Parent / Reference**. Parent remains the normative, unordered, transitive relationship from #17; Reference is informational/non-normative and non-transitive as a relationship. Existing ordinary Sources must never silently lose Rules during migration: the safe default is Source → Parent unless the owner explicitly reclassifies it as Reference.

PR #54 is no longer an owner-test candidate. Its onboarding line is accepted after a complete real confidential non-GitHub corporate-project onboarding. That run exercised reviewed inventory, immutable Evidence, structure-first shelf design, reusable Context selection including GitHub Local, isolated Semantic Handoff placement, split P/E review, deterministic preview/publication, plain raw-text STEP-07 Assignments, and resilient Topic Resource closure for inline `data:` content. Issues #55–#60 hardened installation, inventory/recovery UX, embedded Git handling, immutable Evidence identity, structured-data parity, and isolated semantic-agent guidance. Issue #61 turned that guidance into a deterministic model-neutral Semantic Handoff Workspace harness for STEP 04 structure and STEP 08 placement. Issue #62 then hardened the real STEP-08 owner path and generalized only the task boundary: the registry now owns the next validator, CLI/reset derive supported semantic steps from that registry, and the builder can bind a deterministic subset of the same immutable Evidence snapshot for future narrower tasks while current STEP 04/08 continue to use the full snapshot. STEP-08 regressions prove deterministic ZIP/input binding, exclusion of STEP-04/IDE artifacts, RESULT preservation/explicit refresh, mechanical import before separate validation, and custom-workspace reset behavior. The architecture now records this as Progressive Disclosure between semantic reasoning passes: ContextCanon supplies the bounded task world, a human starts the approved model, and deterministic validation/human acceptance regain control afterward. The 0.9.7 owner-test candidate keeps the 0.9.6 semantic-handoff mechanics intact while repairing first-time STEP 07/08 guidance: the operator PLAN now motivates the remaining journey, reusable Context selection exposes unambiguous copy fragments and rendered Why lines, and semantic handoffs name the fresh isolated environment plus `.contextcanon-handoff/PLAN.md` as the only model entry point. Its completed implementation head passed the complete deterministic suite (303 tests) and self-hosted build/check with zero generated drift. The subsequent live STEP-07 run exposed one remaining usability defect in that same surface: the parser still required Markdown presentation syntax even though the operator guidance presented copy fragments through rendered Markdown. ContextCanon 0.9.8 removes that accidental coupling. Assignments are now plain raw text, the old Markdown form remains accepted for compatibility, and both the raw-text implementation head and subsequent 0.9.8 version/state checkpoint passed 304 deterministic tests plus zero generated drift. The next STEP-09 owner run exposed an independent compiler robustness bug in a Confluence/Chrome-exported Markdown Topic Resource: an inline `data:image/...` target was mistaken for a repository-local file during Resource closure. ContextCanon 0.9.9 treats `data:` targets as self-contained inline content while continuing to follow real local links.

Follow-up Issues #39–#43 capture the next owner-test findings (IDE-friendly STEP 09 diff, clearer STEP 10 purpose, explanatory/documentation-gap views, optional reusable repository-documentation philosophy, and excluding unresolved findings from review-only Source-edit fallbacks). They are recorded future work, not an active development block.

Historical checkpoint sections below preserve the status that was true when each checkpoint was written. References there to PR #13, PR #18 or PR #31 as draft/unmerged are historical, not the current repository state.

## What is implemented in PR #13

The placement proposal remains the strict machine/LLM contract, while `contextcanon-onboarding/STEP-07-placement.md` is the human gate. The editable review is destination-first and can change acceptance, destination, kind/action, title and maintained wording. Canonical Rule and Topic IDs are allocated once on the human side and remain stable across review/preview cycles. Invalid or duplicate stable human-side authoring IDs are rejected when the review is loaded, before preview/publication.

Placement distinguishes `overview`, `rule`, `topic-resource`, `ordinary-documentation`, `state`, `plan`, `authority-mapping` and `unresolved`, with placement actions appropriate to those semantics. Clear source wording can remain exact; light edits and synthesis stay explicit.

Reusable Sources have two visibly different origins:

- `evidence-derived` — the semantic pass found reuse from the supplied exact Source catalog;
- `owner-selected` — the project owner deliberately adds a supplied exact Source independently of what frozen project Evidence claimed.

Both remain bound to exact Node/version/normalized/package identity. Publication resolves durable Git locator, exact commit and Node path instead of writing a transient local developer checkout path. The final publication preview keeps the Source name, origin, version, package digest and Git provenance visible before mutation.

`contextcanon onboard placement-preview` renders exact per-Node `CONTEXT.src.md` deltas, Source changes, durable follow-ups and deferred mutable-Markdown cleanup candidates without mutating the project. `contextcanon onboard placement-publish` revalidates frozen Evidence and review identity, refuses stale Node source after preview, installs exact Source packages, compiles touched Nodes before writing generated output, writes an exact acceptance record, and rolls back its own changes on failure.

The structure review treats ordinary `project-documentation` Markdown as mutable by default. Paths proposed as `authoritative-reference` or `imported-corpus` are preselected as fixed candidates in the human review and can be corrected there; fixed Markdown may be referenced/mapped but is excluded from destructive cleanup planning.

## Owner-review corrections now implemented

The live `ai-workstation` review clarified several UX and semantic requirements that were under-specified in the earlier review candidate.

### Semantic shelves are not repository folders

The structure-discovery instruction now says explicitly that the current repository directory tree is Evidence, **not the taxonomy ContextCanon must preserve**. A non-root Node may use an existing repository directory or a new repository-relative directory that does not exist yet when that is the clearest durable semantic landing point.

This is particularly important for document-heavy projects where many unrelated documents may currently share one folder. The owner first edits the semantic shelf map; structure materialization then creates accepted missing Node directories/skeletons safely. Focused regression coverage exercises a genuinely absent `knowledge/operations` path and proves preview/materialization creates it rather than forcing the Node onto an existing directory.

### The visible onboarding workspace is now the operator runbook

`contextcanon-onboarding/README.md` now presents the workflow as an nine-step numbered sequence from Evidence freeze through placement publication. It visibly marks:

- external LLM handoff 1 — coarse structure;
- human gate 1 — `STEP-03-structure.md`;
- external LLM handoff 2 — placement;
- human gate 2 — `STEP-07-placement.md`.

The checkpoint remains the last ContextCanon-validated state, not a live watcher. Placement checkpoint updates now also retain the exact supplied `--catalog-package` input paths so later commands no longer rely on remembering them from chat/prose. `--owner-source` is explicitly documented as a **one-time review-creation choice**: once written into `STEP-07-placement.md`, preview/publication load that choice from review state and do not require the flag again.

This is intentionally still a visible onboarding workspace rather than pretending a temporary migration workflow is already an ordinary canonical project Context Node. The current correction solves the concrete operator problem with a self-contained runbook/checkpoint without inventing a special transient Node type.

### `promote` means one canonical maintenance surface

The intended steady state is now explicit: when an accepted placement uses `promote`, the destination ContextCanon surface becomes the **single canonical maintenance surface for that meaning**.

Initial placement publication still leaves README/CONTRIBUTING/docs untouched for adoption safety. Any identical source prose that therefore remains is migration debt, not a second authority and not the desired final architecture.

A later cleanup may leave:

- a concise human-facing orientation plus a mechanically derived link to the owning Context Node;
- a reference only;
- or nothing when removal keeps the familiar document clear.

Friendly, informal or simplified wording is allowed in the orientation layer when it improves human understanding. What is forbidden as a steady state is maintaining the same complete rule/explanation independently in both the Node and the old document.

The separate technical contract is now recorded in `nodes/internal/framework-development/docs/onboarding-cleanup.md`. It binds cleanup to exact accepted placement/source bytes, requires whole-document diff review, keeps fixed Markdown and Topic/Resource authorities out of destructive cleanup, and separates semantic replacement suggestions from deterministic mutation. Broad automatic deletion is deliberately **not** implemented yet; the command UX remains unfrozen until another real onboarding validates the simplest flow.

## Owner-testing UX hardening

The second direct `ai-workstation` test exposed an operator-level failure even though the semantic mechanics were working: the workflow still made a returning user reconstruct similar commands, long digests, Source options, hidden validation steps, and artifact order from memory. That is now treated as a product defect, not user documentation debt.

The visible workspace now makes `PLAN.md` the executable operator console. It has nine numbered steps, includes Placement Validate as explicit Step 6, renders exact snapshot-bound copy/paste commands, remembers Source-catalog inputs and owner-selected Source state, and numbers artifacts so alphabetic file order follows the workflow (`STEP-02a-...` through `STEP-09-...`). CLI `--help` uses those same names.

`contextcanon onboard reset <snapshot> --from N` is now a safe testing primitive. Structure materialization and placement publication journal the ContextCanon-managed before/after bytes. Reset verifies the recorded after-state before rollback, preserves frozen Evidence, and refuses to overwrite later human edits. Older pre-journal runs get only a conservative cleanup of unmistakable untouched onboarding skeletons. Opening/resetting an older owned workspace refreshes its framework-owned PLAN to the current runbook rather than leaving stale step numbers behind.

If the visible workspace has been deleted entirely, reset now recreates the ContextCanon-owned workspace as well. The recreated `PLAN.md` is immediately bound to the preserved Evidence snapshot, marks the requested restart checkpoint, and contains the concrete restart/reset commands instead of an empty command placeholder. A foreign existing directory is still never taken over.

The placement reasoning pass also performs the semantic condensation now, while the owner is already thinking about the meaning: stable Overviews are concise summaries rather than copies of volatile version/platform prose; version/compatibility belongs in state; long snake sentences should be split into atomic findings/bullets; and architecture documents are not retained as Resources merely because of their filename when their durable semantics belong canonically in Nodes. Overview/State/Plan wording is presented to the human as `Summary` in the placement review.

## Real `ai-workstation` vertical validation

The earlier publication proof reused the original project bytes rather than a new live-repository interpretation:

- project commit: `4106fec3f7726d6c9bfedd70d30d9ed025b7c166`;
- reproduced frozen Evidence: `2a926bf353b252db4039e5c4b63b39abad6bab46c11982e88b3eb17e19cf203d`;
- accepted existing root Node ID: `aea56adf-2a26-43f0-b712-3bbeab7a3097`;
- seven accepted child/group Nodes;
- 33 Evidence-based placement findings;
- owner-selected Development Workflow Source `c4c94726-3cc7-4df6-b779-72bbf9c06f40`, package `1d82c87e4f4140791f354c9d9479df845eb65c13fce1c664ecb05bec9532c8eb`.

The human review resolved the Evidence-only version ambiguity as owner input: `pyproject.toml` should track the repository release version represented by CHANGELOG rather than leaving two stale independent version streams.

The disposable-clone publication test proved all of the following in one vertical run:

- all 8 accepted Context Nodes received their reviewed local deltas;
- existing root identity and unrelated authored root content survived;
- child Node IDs remained stable;
- frozen Evidence-covered project files remained byte-identical;
- root and child-local Rules, Overviews and cross-directory Topic/Resource routing materialized correctly;
- Development Workflow was pinned with exact package identity and durable Git provenance;
- accepted state/plan/ordinary-documentation semantics remained visible as 6 durable follow-ups;
- every resulting Node compiled with zero generated drift;
- the second preview showed the placement already materialized;
- the second publication changed 0 Context sources and reproduced acceptance digest `a206e3423e9ffaccf7c3f7a1a0e2f140251a834f3c6eaf9764cd952b95e509c4`.

The real frozen Evidence did not produce an accepted authority-mapping finding, so none was invented merely to exercise that feature. Fixed-authority mapping remains covered by deterministic framework validation/tests.

## Current verification state

The owner-testing hardening candidate now has **142 deterministic tests** after adding focused coverage for numbered CLI help and stale-PLAN refresh during reset. The preceding temporary hardening workflow already proved the 139-test implementation slice plus zero generated drift and removed its own temporary files before product commit `ee4c63772d0fe648347359f5e725b61c44452d54`.

This final documentation/help polish is validated by a temporary self-deleting workflow that runs Python compilation, all 142 tests, `contextcanon build --all .`, `contextcanon check --all .`, and `git diff --check` before it is allowed to create the clean product commit. The temporary workflow and helper script are removed from that commit.

Because bot-authored commits can produce GitHub's `action_required` result for the normal pull-request workflow, the clean product tree must then receive a repository-authored no-content checkpoint commit and a normal exact-head PR workflow. That final CI result, not the temporary harness alone, is the review proof.

## Latest reset recovery verification

The missing-workspace reset correction is covered by a direct regression test and passed ordinary PR workflow #482 / run `33498482979`. The final repository-authored checkpoint must retain the same product behavior, zero generated drift, and no temporary finalizer files before the owner reinstalls for the next `ai-workstation` run.

## Boundaries that intentionally remain

PR #13 still does **not** perform destructive onboarding cleanup. Initial publication remains non-destructive. The later cleanup contract is now explicit, but implementation awaits another real review of the desired user experience rather than growing a second long ceremony prematurely.

The project also does not yet choose a remote Node-library registry/distribution architecture, invent a special GroupNode type, make navigation hierarchy imply Source inheritance, automatically splice state/planning findings into arbitrary prose, or build a browser UI. Those remain separate questions to answer from further real use.

Normal ContextCanon-native project evolution is distinct from one-time migration onboarding: after adoption, humans edit canonical `CONTEXT.src.md`/project documentation and use normal build/check workflows rather than repeatedly re-running migration Evidence analysis.

## Immediate next step

Resume the real `ai-workstation` owner test on the exact clean head of draft PR #18 using the Issues #21–#24 human-scale Source-update and Parent-propagation UX. Do not merge without explicit project-owner approval.

## Latest live Step-4 owner-test verification

The next direct `ai-workstation` test exposed two additional operator issues and one real Step-4 collision bug. The generated PLAN now places an explicit one-line pointer immediately above the checklist to the detailed copy/paste section, and the exact command section defines one shell-native `SNAPSHOT` variable so the long content-addressed Evidence path is written once rather than repeated through every command.

Structure preview/materialization no longer treats a provably ContextCanon-generated root `CONTEXT/` directory or the root `.context/onboarding/` namespace as a project-owned collision merely because the namespace exists. Recovery remains conservative: a missing root `CONTEXT.src.md` is recoverable only when `.context/package.json`, generated `.context/context.yaml`, or prior ContextCanon acceptance state proves one unambiguous stable root Node ID. Existing generated `CONTEXT.md`/`CONTEXT/` bytes are accepted only when their generated ownership can be verified; a foreign `CONTEXT/` directory still fails before mutation. Root recovery preserves the established Node ID, name, and version rather than allocating a replacement UUID.

Focused coverage reproduces the exact failing shape and also proves the foreign-directory refusal. The complete suite now passes **144/144 tests**, followed by full `contextcanon build --all .`, `contextcanon check --all .`, and `git diff --check` with zero generated drift. PR #13 remains draft and unmerged; the next action is continued project-owner testing on a normal exact-head CI checkpoint.

## Latest child-node restart recovery

The next live `ai-workstation` Step-4 run exposed `bootstrap` with a missing `CONTEXT.src.md` but existing `.context` machine state. Recovery is now Node-local: every accepted Node may recover its authoring skeleton only from its own verifiable generated identity/state; only the project root may additionally use prior onboarding acceptance records. This preserves stable child IDs across reset/retest cycles without weakening foreign-path collision protection. Focused regressions cover both successful child recovery and refusal of unknown child `.context` entries.

## Latest placement transformation owner-test correction

The active PR now treats placement review as the complete migration cockpit rather than a destination-only findings report. Promoted mutable-Markdown meaning can carry an exact reviewed Source After transformation in the same semantic proposal and human gate. Publication applies accepted source-document edits transactionally with Context Node authoring and preserves idempotency by recognizing the exact reviewed post-migration bytes. Frozen Evidence remains immutable review input; fixed Markdown, non-Markdown technical authorities and unrelated Evidence remain protected from this cleanup path. Placement now publishes reviewed State/Plan as local `## State` / `## Plan` authoring in the destination `CONTEXT.src.md`; generated `CONTEXT.md` carries them as operational project context, while reusable Sources do not inherit them. Exact Source catalog and owner-selected Source inputs are now also retained in snapshot-owned run state so reset cannot forget them.

## Latest State/Plan publication completion

The active onboarding path now treats State and Plan as first-class local Node content. Accepted placement State/Plan findings are written transactionally with the rest of Node authoring, shown as `Into Node — editable` during human review, included in publication preview, and removed from migration follow-up. They render into Official Context and local machine state but are deliberately excluded from inherited Source semantics.

## Latest shared Source-edit parsing correction

The real `ai-workstation` Step-7 review exposed a parser boundary bug when one promoted finding owns more than one Source After edit. The renderer correctly materialized each Source edit once, but the parser previously scanned from one Source-edit marker until the next placement item/Source heading, so a sibling Source edit under the same finding contributed a second `Source edit note:` and caused validation to fail. Source-edit parsing now stops at the next Source-edit marker as well; multiple non-overlapping edits under one finding round-trip independently.

## Latest placement-summary and cockpit correction

The real `ai-workstation` Step-7 review showed that the LLM could still satisfy the earlier placement prompt with version-heavy stable Overview, comma-heavy State, and Source After replacements that were little more than “see Project Context”. The semantic instruction now requires stable Overview to shed volatile compatibility already modeled as State, makes Overview/State/Plan findings bullet-sized, and requires a useful plain-language gist plus the canonical Context link wherever a human-facing source location remains useful. STEP-07 also keeps a conservative human escape hatch: an unambiguous mutable source range omitted by the LLM is rendered as an optional review-only edit defaulting to reject, so the owner may correct the source aftermath in place without reconstructing paths/ranges. Single-finding source edits no longer print a tautological self-reference such as `Linked promoted findings: P-004`; genuinely shared edits still point to the one editable owner block.

## Latest placement semantic-integrity correction

The latest real `ai-workstation` placement review exposed a more important invariant than wording quality: Source After cleanup must not be able to remove a fact merely because another duplicate passage happens to mention it elsewhere. The placement instruction therefore performs a per-edit zero-loss audit against the exact frozen source range. Every removed substantive fact must remain in the source summary or be carried by linked promoted findings whose Evidence cites that removed range. Stable Overview can still shed volatile versions, but the corresponding State findings must explicitly carry those facts from the same mixed source.

Open semantic questions discovered during onboarding are now first-class local project state. `unresolved` findings require a destination Node and action `promote`; publication renders them under that Node's State as `Open question: ...`. The question remains unanswered and can be investigated after onboarding, so semantic archaeology improves the project backlog without turning the migration itself into a research project.

The Step-07 cockpit now visibly marks editable controls, destination content and Source After replacement regions with `✏️ EDITABLE` labels that survive ordinary rendered Markdown views. Review-only optional source cleanup is explicitly independent from finding acceptance: leaving an H-edit at `reject` keeps the source byte range unchanged while the promoted finding may still be accepted. Automatically invented H-fallbacks are deliberately withheld for Markdown retained as Topic/Resource and for CHANGELOG/patch history.

## Active Fast Track boundary

The current project-owner testing sequence is explicitly recorded as **Fast Track status — ACTIVE** in PLAN. Its scope is the live `ai-workstation` onboarding corrections through the next coherent owner-review candidate. Fast Track reduces repeated intermediate ceremony but does not alter authority: PR #13 remains draft/unmerged, unknown failures still require investigation, and final owner review plus exact-head merge verification remain mandatory. The reusable Development Workflow now requires both the ACTIVE scope/exit checkpoint and a later CLOSED checkpoint when ordinary cadence resumes.

## Latest Source-edit blank-separator validation correction

The next real `ai-workstation` placement validation exposed an intentionally narrow mismatch between semantic provenance and contiguous Markdown editing. A reviewed Source After edit may need to span a blank separator line between two Evidence-backed blocks; requiring a promoted finding to cite that empty line adds no semantic safety and rejected an otherwise sound proposal. Placement validation now requires linked promoted Evidence to cover every non-blank line in the edited frozen range while allowing blank/whitespace-only separators. Content-bearing headings, table rows, comments and prose remain covered or validation fails with the exact missing line numbers.

## Latest remembered owner-Source recreation correction

The real `ai-workstation` production review exposed that `placement-review` loaded persisted owner Source specs from snapshot-owned `run-inputs.json` but still passed only the current CLI `--owner-source` arguments into review creation. As a result, a reset/recreated Step 7 could silently lose the previously selected Development Workflow Source even though machine state still remembered it. Review creation now uses the remembered owner choice when the review file is absent, while repeated validation of an existing human review keeps the one-time owner-selection boundary unchanged.

## Latest first production post-publish checkpoint

The real `ai-workstation` onboarding has now crossed the end-to-end boundary: the project owner accepted the placement review and completed publication locally, then began inspecting and planning normal work from the resulting Nodes. This is the first run where ContextCanon is being judged not only as an onboarding pipeline but as the project's ongoing working context.

The completed run exposed a clear next UX layer. Structure review needs the same visible edit affordance as placement review but with quieter markers; placement review needs an inline glossary of its editable decisions/kinds/actions; and Source After review is still cognitively expensive because source-file transformations can combine findings from distant parts of the destination-first review. A future source-file-first audit surface should show exact before/after text and direct landing destinations for every removed meaning.

Normal authoring also has an ergonomics gap: the executable source format currently requires compiler-managed stable IDs for Rules and Topics, so adding a new Rule by hand still requires a `ctx:rule` ID. Stable identity remains correct, but ordinary authors should receive a ContextCanon command/write mechanism that allocates those IDs rather than editing invisible bookkeeping manually.

Most importantly, post-publication inspection sharpened the semantic-parent requirement. The owner-accepted hierarchy from onboarding Step 03 should become an explicit accepted composition relationship rather than remain only onboarding structure metadata. This should not be implicit filesystem inheritance. The reviewed parent relationship should pin an accepted Parent package into the Child, letting the Child keep its previous effective context until a Parent update is reviewed and accepted. Existing compiler behavior already composes inherited Rules transitively, but Topics are explicitly local-only today; the next architecture block must define inherited Topic/resource package semantics and render the complete effective Rules + Topics in every Node's `CONTEXT.md`.

The known legacy in-flight owner-Source recovery defect remains deferred. The first real published `ai-workstation` run may therefore lack the intended Development Workflow Source. The Fast Track stays ACTIVE while the owner inspects the published Nodes and the project transitions to a new chat; PR #13 remains draft/unmerged and requires explicit owner approval before any merge gate.

## Latest Block R1 review-surface checkpoint

The first post-publish UX slice is complete. Step 03 now marks the editable semantic Node tree with quiet visible cues instead of relying only on hidden comments. Step 07 is self-contained about Decision, Destination, Kind, derived Action, Wording and Review-note semantics, and its editable regions use lower-noise visual boundaries.

`Action` is no longer an independent human control in placement review. The renderer shows it as derived from `Kind`, and the parser deterministically reconstructs the only valid Kind→Action mapping. Stable review semantics and the existing placement proposal contract are unchanged. The remaining Block R work — source-file-first transformation audit, ordinary post-onboarding authoring ergonomics, semantic parent composition/Topic inheritance and Source-update UX — remains pending. Fast Track stays active and PR #13 remains draft/unmerged.

## Latest Block R2 normal-authoring checkpoint

Normal ContextCanon-native project work no longer requires authors to invent hidden Rule/Topic IDs. `contextcanon author rule` and `contextcanon author topic` write the same ordinary `CONTEXT.src.md` syntax humans already maintain, allocate one stable `RULE-...` / `TOPIC-...` identity, validate the resulting Node, and leave build/check explicit. There is no secondary authoring database.

The reusable Source-format guidance now records the minimal post-onboarding loop: read effective `CONTEXT.md`, edit `CONTEXT.src.md` and natural Resources, use the authoring commands for new identified elements, build, check, and review Source candidates explicitly before acceptance. The remaining Block R work is the source-file-first transformation audit plus the larger semantic-parent/Topic-inheritance and Source-update UX blocks. Fast Track remains active; PR #13 remains draft and unmerged.

## Latest Block R3 source-transformation-audit checkpoint

The remaining post-publish review-UX gap is closed without creating a second human gate. Every successful `contextcanon onboard placement-review` validation now deterministically regenerates `STEP-07a-source-audit.md` from the currently parsed `STEP-07-placement.md`. Step 07 remains the only editable placement truth; the audit is explicitly generated/read-only and reset together with Step 07.

The audit reverses the review axis from destination-first to source-first. Source edits are grouped by original file and exact frozen range; each shows exact Before, the decision-dependent effective After (or unchanged source for rejection), any non-applied candidate replacement, and every linked P-finding with its current decision, destination Node, Kind/derived Action and reviewed destination content. This makes zero-semantic-loss review possible from one source transformation without hunting across unrelated finding sections.

Blocks R1-R3 now close the immediate production review/authoring UX findings. The next substantial Block R work is semantic parent composition: persisting the owner-accepted Step-03 hierarchy as explicit accepted package relationships, extending inheritance to Topics/resources, and rendering complete effective context. Source-update discovery UX remains a later adjacent slice. Fast Track remains active; PR #13 remains draft and unmerged.

## Latest Block R4a effective-Topic package checkpoint

Topics are now effective transitive package semantics rather than local-only presentation. The compiler turns local Resource targets into origin-Node-namespaced package paths and carries stable Context-Node target identity in compiled Topic targets. `CompiledPackage.topics` therefore contains inherited plus local Topics, and descendants can compose them without parsing generated `CONTEXT.md` or consulting the Source repository.

Inherited Resource trees use `CONTEXT/references/<origin-node-id>/...` (with deterministic hashing only for path-unsafe IDs). This makes the collision rule structural and Source-order-free: the same stable origin path with identical bytes deduplicates through diamonds; different bytes at that path fail compilation/review. Pinned external Source packages can now provide Topics and Resources entirely offline. Official `CONTEXT.md` renders inherited Topics grouped by origin alongside local Topics; inherited Context-Node navigation shows the stable target identity when no consumer-local link can safely be promised.

This deliberately precedes the Parent relationship itself. The next Block R slice can now model an accepted semantic Parent as a distinct exact package edge while reusing the already-general Rule/Topic composition machinery. Fast Track remains active; PR #13 remains draft and unmerged.

## Latest Block R5 step-1 semantic-Parent checkpoint

ContextCanon now has an explicit `## Parent` authoring relationship. Parent is always an exact immutable package pin and remains distinct from ordinary reusable Sources in parsed state, compiled state, human rendering, machine YAML, package metadata and deterministic diff. Filesystem nesting still carries no composition meaning.

The compiler composes the accepted Parent package through the same Rule/Topic/Resource conflict machinery as Sources, while the normalized semantic digest records the Parent role separately. Existing packages without Parent metadata remain valid because the optional Parent semantic field is absent when no Parent exists. Normal builds load the Parent only from the Child's local immutable package store and never dereference the Parent locator.

R5 step 2 is next: persist the owner-accepted Step-03 hierarchy during onboarding publication and install the exact resulting Parent package into each Child. PR #13 remains draft and unmerged; Fast Track remains active.

## Latest Block R5 step-2 onboarding-Parent publication checkpoint

Structure-first placement publication now preserves the owner-accepted Step-03 hierarchy as exact semantic Parent pins. Preview evaluates every accepted structure Node parent-to-child with the normal compiler behind a read-only overlay: reviewed future `CONTEXT.src.md` text, accepted Source-After Resource bytes and exact catalog packages are visible to compilation without mutating the project. The Child pin therefore names the exact final Parent package from the same reviewed publication, including any Parent meaning or Resource bytes being changed in that publication.

Publication writes the reviewed source/document deltas transactionally, installs direct reusable Source packages, then walks the semantic Parent chain from roots to leaves. Each final Parent artifact is installed into the Child's local immutable `.context/sources/<package-digest>/` store before the Child is compiled. Acceptance records preserve the Parent edge and exact package identity; rerunning the same reviewed publication is idempotent.

R5 step 3 is next: give Parent updates the same non-live candidate/review/accept safety as reusable Source updates. PR #13 remains draft and unmerged; Fast Track remains active.

## Latest Block R5 step 3 Parent-update checkpoint

Semantic Parent updates now have their own explicit `contextcanon parent review` / `contextcanon parent accept` gate. Ordinary Child builds remain pinned to accepted package bytes and never dereference the live Parent locator. Review explicitly compiles the current same-project Parent into a content-addressed candidate, validates it against the Child's real Rule/Topic composition and stores an exact receipt; accept installs and pins exactly that reviewed snapshot even if the live Parent changes again afterwards. R5 now proceeds to the full transitive Parent-chain proof.

## Latest Block R5 step 4 Parent-chain checkpoint

The complete scoped-context chain is now regression-proven: a reusable Development Workflow Source attached at a project ancestor reaches a deep subsystem Tool through immutable Parent packages together with project/subsystem Rules, Topics and exact Resource bytes, while an unrelated sibling contributes nothing. The leaf remains compilable from its direct Parent package even after upstream Source/Parent authoring files are removed, demonstrating that the semantic chain is accepted package reachability rather than filesystem recursion. R5 now proceeds to migration/idempotency/recovery for an already-published ai-workstation-like tree.

## Latest Block R5 complete semantic-Parent checkpoint

Block R5 is complete. The accepted Step-03 hierarchy is now durable package semantics rather than a review-only tree: non-root Nodes pin exact Parent packages, ordinary builds are non-live, Parent changes require explicit review/accept, reusable Sources and complete effective Rules/Topics/Resources flow through the Parent chain without sibling leakage, and already-published pre-Parent placements have a narrow exact-byte migration path with idempotent republish and Step-9 recovery of the prior acceptance/package state. The next Block R work is R6 Source-update discovery UX.

## Latest Block R6 step 1 Source-discovery checkpoint

Git-backed reusable Source discovery now distinguishes the accepted Git provenance from the moving update-discovery surface. A Source pinned by current onboarding to an exact old commit can explicitly `source fetch` the repository's newer default-branch package; ContextCanon immediately freezes the candidate under its package digest and records the exact discovered Git commit beside it. Normal build and accepted Source pins remain untouched. R6 proceeds to binding review/accept to that exact candidate without live pulls.

## Latest Block R6 step 2 exact-Source-update checkpoint

Reusable Source review/accept is now bound to the exact Git candidate provenance frozen during fetch as well as package identity and consumer state. The remote may move again after review without changing what accept means; acceptance never contacts it. Current exact-commit Source pins advance to the reviewed candidate commit, while historical symbolic discovery refs remain symbolic. Normal builds remain fully offline against accepted local package bytes. R6 proceeds to documenting and proving the ordinary daily update loop.

## Latest Block R complete first-production-use checkpoint

Block R is complete and the owner-approved Fast Track is CLOSED. ContextCanon now has human-readable onboarding review surfaces, simple normal Rule/Topic authoring, source-first migration audit, transitive package-safe Topics/Resources, explicit immutable semantic Parent chains with safe update/migration/recovery, and a complete reusable-Source fetch/review/accept loop whose normal builds remain offline on accepted packages. The next useful validation is the real published `ai-workstation` tree: migrate its reviewed Step-03 hierarchy to Parent pins and exercise work from a subsystem Node. PR #13 remains draft/unmerged pending explicit owner approval.

## Latest Block S real machine-state resource determinism checkpoint

The project owner's current `ai-workstation` machine snapshot exposed a compiler-0.4 package feedback loop: an exact Topic Resource (`SECURITY.md`) linked to generated `CONTEXT.md`, so resource closure copied whichever generated Official Context happened to exist and then followed its `CONTEXT.src.md` edit link. The placement acceptance therefore recorded a different root package digest from the package actually written by the same Step-9 journal even though normalized semantics and `CONTEXT.src.md` bytes agreed. Compiler 0.5 now treats a Markdown closure link to its owning Node's generated `CONTEXT.md` as a deterministic package-local bridge to the package's top-level Official Context. It never reads previous generated bytes, preserves the exact authored Resource bytes and link shape, avoids copying `CONTEXT.src.md` merely through generated output, and lets normal output cleanup remove the old compiler-0.4 copy. A regression reproduces the stale generated-context/resource-tree shape and proves first-build/second-build package identity plus zero drift. Block S proceeds to explicit recovery/re-adoption of the lost legacy Development Workflow owner Source.

## Latest Block S explicit Source re-adoption checkpoint

A reusable Source that is genuinely absent from old machine/onboarding state is no longer treated as reconstructible history. `contextcanon source adopt <package-node> --node <consumer>` provides a normal post-onboarding first-adoption action: it fully verifies the exact published package, requires a clean Git package path, freezes origin/exact HEAD/node-path provenance, validates the future consumer composition before mutation, installs the immutable package, and atomically adds one ordinary Source declaration. Historical placement acceptance remains unchanged. Exact repeat adoption is idempotent; an existing Source identity with different package state is refused so updates stay on fetch/review/accept. This gives the real ai-workstation a safe way to explicitly re-adopt the Development Workflow at the root without replaying its 58 accepted placement decisions. Block S proceeds to the combined real-machine upgrade proof with Source plus Parent chain and offline descendant context.

## Latest Block S complete real machine-state upgrade checkpoint

Block S is complete against a compact regression distilled from the owner's supplied `ai-workstation` machine state. The exact nine authored Node identities produce eight semantic Parent edges; compiler-0.4 generated-Resource feedback is removed; a genuinely lost legacy owner Source is recovered only through explicit normal `source adopt`, not invented historical state; and the combined upgrade is proven end-to-end. The safe order is: migrate the still-byte-exact legacy placement to Parent pins first, explicitly adopt the current Development Workflow package at the root, then review/accept Parent updates top-down. Goose and Ansible receive the workflow plus only their own ancestor/local project context, siblings remain excluded, and a deep leaf still compiles with the workflow Resource after both the original reusable Node checkout and the root's direct Source package are removed. Historical placement acceptance remains byte-stable through ordinary Source adoption and Parent updates. PR #13 remains draft/unmerged pending explicit owner approval.

## Block T publication-readability candidate

The final pre-publication polish is implemented for owner acceptance. Canonical authoring now says `Parent Context Node` and `Local Overview` / `Local State` / `Local Plan` / `Local Rules` / `Local Topics`; the parser keeps the old headings as migration aliases but rejects mixed duplicate aliases. Placement publication moves the Parent Context Node relationship before local semantic sections.

Immutable packages now authenticate a flattened list of effective imported Context origins. A deep generated `CONTEXT.md` therefore shows the direct Parent plus every effective imported Context Node with accepted version, relation/provenance and an offline local carrier-package link, while existing Parent/Source pins remain non-live and sibling isolation is unchanged. Machine YAML and package manifests expose the same exact imported identities.

Node directories without a project-owned README receive a tiny marker-owned generated README doorplate linking Official Context, local authoring truth and the ContextCanon project. A foreign/project README is never overwritten or adopted. The doorplate is repository orientation only and is deliberately excluded from immutable package identity.

The remaining owner gate is a final readability inspection on the real `ai-workstation` root, Goose and Ansible. PR #13 remains draft/unmerged; the project owner will perform the final GitHub merge explicitly after the exact clean head passes its merge gate.

## Latest Block U reusable-Context onboarding UX checkpoint

The final owner-UX correction turns reusable Context setup into its own human gate between accepted project structure and placement reasoning. `STEP-05-reusable-contexts.md` owns Catalog locations, sparse project-Node ← reusable-Context assignments, and the durable Why for each relationship. Human operators no longer have to reconstruct Source UUIDs, package digests, target Node keys, or one-time Catalog/owner-selection CLI options during normal onboarding. Exact immutable identities remain machine state.

The generated onboarding PLAN is now a ten-step operator console. Each STEP keeps the same number/title vocabulary as the artifact names, a novice-oriented explanation, completion checkbox, exact command, and artifact guidance together instead of splitting a top checklist from lower instructions. STEP 05 precedes the placement LLM, and accepted assignments plus their Why are explicit placement-reasoning input so inherited reusable guidance is not proposed again as duplicate local meaning.

Source relationship rationale is durable provenance rather than a Rule: direct Source authoring records the Why, immutable imported context carries it through accepted Parent packages, and descendants can therefore explain both where inherited Context came from and why the reusable Context was attached. Ordinary builds remain offline and Parent/Source package pins remain immutable.

The final product commit is created only after the focused onboarding/Parent/package regressions, the complete deterministic suite, `contextcanon build --all .`, `contextcanon check --all .`, diff hygiene, temporary-helper cleanup, and a second post-cleanup check all succeed. PR #13 remains draft and unmerged; the next action is the project owner's real `ai-workstation` test starting again at STEP 05.

## Latest STEP-05 path-input owner-test correction

The first real reusable-Contexts human gate exposed two UX defects despite the underlying Source model being correct. Catalog input was parsed as one exact Markdown spelling (`- `PATH``) rather than as a path value, so an ordinary pasted Windows path failed with a formatting error. STEP-05 also used headings and invisible HTML markers instead of the preview-visible editable-region cues already established in placement review.

The correction makes Catalog path input forgiving and canonicalizing: plain path, optional Markdown bullet, and optional quote/backtick wrappers are accepted as equivalent human input, then the rerendered file uses the canonical Markdown form. STEP-05 now gives a concrete Windows example and visibly brackets both editable regions with the shared `✏️ Editable ...` / `End editable ...` grammar. The framework-development Context now records this as an explicit rule for future generated human gates so preview-mode users do not have to infer editability from hidden comments.

## Latest STEP-05 assignment-copy owner-test correction

The next real owner interaction exposed a presentation/grammar mismatch: the generated project Context Node list looked like material intended to be copied upward, but its lines contained only the Assignment target. Pasting such a line into the editable Assignment section necessarily failed because the reusable Context name/version were absent.

STEP 05 now renders complete copy-ready Assignment first lines after Catalog discovery. They are grouped by reusable Context and pair each visible project Node with that Source using exactly the syntax the parser accepts. The list is explicitly a syntactic copy aid, not a semantic recommendation or preselection. ContextCanon deliberately does not infer a Source from an incomplete line; instead the error points directly to the generated copy-ready section. The operator copies one complete line, adds the durable `Why:`, and keeps only the relationships that should actually exist.

## Latest owner-test update UX checkpoint

Issues #21–#24 now turn the first normal post-onboarding reusable-Context update into an operator-scale workflow. `contextcanon --version` exposes the installed tool version; Sources can be selected by human name; central `contextcanon.yaml` holds concise operational Git/local discovery configuration while accepted immutable pins remain inside each consumer Node; `source update` supports one-off refs without persisting them; and `parent propagate --all` reviews/accepts every applicable semantic Parent edge top-down without per-Node skip policy. Local exceptions remain ordinary ContextCanon Override/Remove semantics.

For existing projects such as the owner-tested `ai-workstation`, the first guided `source update` can start from legacy inline Git metadata and, after candidate discovery succeeds, record equivalent central discovery configuration without changing the accepted package pin. Exact legacy commit refs migrate to default-branch discovery so the old update semantics are preserved, while an explicit one-off `--ref` remains ephemeral. The implementation is guarded by 231 deterministic tests plus self-build, zero-drift `check --all`, and diff hygiene.

## Explicit Node-name metadata correction

Issue #25 removes the implicit Node-name syntax from the Markdown H1. Canonical Node names are explicit `ctx:node name="..."` machine metadata; H1 wording is ordinary presentation and may change without changing normalized Context semantics. Structure materialization and all self-hosted ContextCanon Nodes use the explicit form.

## Latest Source-update review readability and version discipline

The real `ai-workstation` owner test confirmed that guided Source update, one-off `--ref`, and automatic `contextcanon.yaml` migration work correctly. The same run exposed two UX/integrity issues: immutable digests appeared before semantic meaning, and the changed Development Workflow still reused `0.2.0-draft`. PR #18 now presents a compact human summary before technical fingerprints and enforces human-meaningful package versions. SemVer-shaped unchanged versions receive only the minimum automatic patch bump, with an explicit reminder to consider a higher minor/major version; deliberately higher human versions are preserved. External candidates that changed package identity while reusing the accepted version are rejected.

## Latest Issue #27 maintenance UX and Windows propagation finalization

The real post-onboarding `ai-workstation` owner test now has a complete human-scale maintenance path. `contextcanon source update` explains the currently used reusable Context, the candidate found, the external change, the effective local impact, the explicit Y/N decision, and the downstream Parent/Child reviews in that order. `contextcanon propagate` is the normal top-level guided entry for carrying an already accepted Context change through semantic descendants; each changed Child remains separately gated, while already-current relationships are skipped compactly on rerun.

The same owner run exposed a real Windows failure while accepting the Parent update for `Windows and WSL bootstrap`: the reviewed immutable package was staged successfully, but the final directory publication failed with `WinError 5` during `os.replace`. Immutable package publication now retries only that final atomic rename on transient `PermissionError`/`FileExistsError`, continues to verify any destination that appears concurrently by exact package identity, and still refuses different content. Earlier successfully accepted propagation steps remain valid; rerunning propagation resumes by reporting those edges as `Already current` and continues at the first stale Child.

The public CLI/package version is `0.7.3`. The final Issue #27 product gate passes Python compilation, the complete deterministic suite of 247 tests, `contextcanon build --all .`, `contextcanon check --all .`, and `git diff --check`. A dedicated Windows Server 2025 runner additionally proves both the forced transient-package-publication retry and propagation resume behavior. The ordinary pull-request workflow is green on the repository-authored exact-tree checkpoint after temporary verification markers are removed.

PR #18 remains Draft and unmerged. The next project-owner action is to reinstall the exact final PR head in `ai-workstation`, rerun `contextcanon propagate`, confirm the already-current edges are skipped, finish the remaining Child reviews, then rebuild/check that consumer repository. No merge is authorized implicitly by this verification.

## Final Issue #27 owner acceptance

The project owner completed the real `ai-workstation` maintenance run with ContextCanon 0.7.3 after the Windows resume fix. All remaining Parent/Child updates were reviewed and accepted individually, `contextcanon build --all .` completed, and `contextcanon check --all .` reported `ok` for the root plus all eight Child Nodes. Repeating the maintenance flow on that resulting state is idempotent. The owner explicitly accepted the final Source-update and propagation wording as clear and understandable.

The UX lesson from this run is recorded under Issue #27 rather than hardened into another Framework Development Rule yet. Human-facing flows were most successful when they presented current state, newly found change, effect of the offered action, the operator's checks/decision, and the next step before technical identities/mechanics. Representative end-to-end consumer use remains the preferred validation method; when the development harness cannot execute that consumer workflow directly, an explicit owner walkthrough is the UX gate. No specific IDE or agent tool is part of the product contract. This remains covered by the existing vertical-validation rule plus Issue #27 until the pattern proves independently reusable enough to justify another Rule.

PR #18 is therefore ready for project-owner merge review. Its exact merge head must remain green, and the merge itself still requires the project owner's explicit action. After merge, perform the normal accepted-baseline reconciliation before starting new framework development.


## Post-merge baseline reconciliation — PR #18

PR #18 was squash-merged to `main` as `2fb8368b15a7ef93a46012e0a0583bb795e174fe`. Issues #14–#27 closed with that merge. The accepted product baseline is ContextCanon CLI/package 0.7.3 with compiler 0.6.0. The real `ai-workstation` maintenance run completed Source update, all eight individually reviewed Parent/Child propagation steps, rebuild/check across all nine Nodes, Windows interruption/resume, and an idempotent rerun.

Issue #28 is documentation-only reconciliation of this accepted fact; it introduces no product semantics.

## Post-merge baseline reconciliation — PR #31

PR #31 was squash-merged to `main` as `d285ae09795994239a802ce50342404fadd482b7`. Issues #30 and #32–#38 closed with that merge. The accepted product baseline is ContextCanon CLI/package 0.8.0.

The final exact branch head `b2abfac4c996809f83ae0e96a5ddf1b05c75f20b` passed PR workflow #901 / run `35127260963`: 262 deterministic tests, generated-output verification with zero drift, and installation of `contextcanon==0.8.0`. The real `Llama_Dispatcher` onboarding completed publication with review digest `7c1712d0327fdd44759784e6c0511ed63386795ec73790e510ff895fe85de0a4` and acceptance digest `c72b6bb4b0df3d1df657407f72feaa7ea899ba7189284fd9dd7269dae4089255`.

Follow-up Issues #39–#43 are recorded for later work; no new framework development block is active.

## Issue #77 — decided linked findings may permit Source edits

Onboarding Source-edit acceptance now distinguishes **decision completion** from **promotion acceptance**. A linked P finding at `accept` or `reject` is decided; only `pending` blocks accepting the linked E edit. This lets an owner deliberately reject stale or otherwise non-canonical meaning from ContextCanon while still accepting the exact reviewed rewrite of the original mutable Markdown range.

The split E review sheet explains that `reject` means “do not promote this meaning into ContextCanon”, not “this statement was never valid”. Focused regressions cover both `P=reject + E=accept` and the still-invalid `P=pending + E=accept` case. PR #78 remains unmerged pending explicit owner approval.


## Issue #79 — runtime development provenance without release micro-bumps

ContextCanon now separates the stable release baseline from the exact development checkout identity. `pyproject.toml` is the single canonical release-version source; `src/contextcanon/version.py` derives `__version__` from that source in a checkout and falls back to installed distribution metadata for release artifacts.

`contextcanon --version` now reports Git provenance when the executable is running from a Git checkout: branch/ref when available, short commit SHA, and `dirty` when the working tree differs. A detached checkout is shown explicitly as `detached@<sha>`. Installed artifacts without checkout metadata keep the plain release version.

The reusable Development Workflow now carries CCW-014, so projects can keep release versions stable during review/branch work while still exposing exact VCS identity. GitHub, GitHub Local, and ContextCanon Framework Development consume Development Workflow `0.3.4-draft`. PR #80 is the unmerged review candidate.


## Issue #84 — reusable Python version-provenance implementation guide

Development Workflow now contains a narrow implementation Topic for CCW-014. The Resource `docs/version-provenance-python.md` documents the dependency-free pattern proven by ContextCanon itself: one release version in `pyproject.toml`, runtime Git branch/ref + short SHA + dirty state for editable/source checkouts, distribution metadata fallback for installed artifacts, argparse integration, and focused real-Git tests.

The guide explicitly treats commit SHA as immutable identity and branch/ref as human orientation, and keeps a shared runtime library out of scope until multiple projects need materially richer common behavior. GitHub, GitHub Local, and Framework Development consume Development Workflow `0.3.5-draft`. PR #85 is the unmerged review candidate.


## Issue #82 — Semantic Handoff copies are outside live Node discovery

A real `github-local` onboarding exposed that the STEP-12 reset journal took a live repository snapshot with shared `discover_nodes(project)`. Semantic Handoff workspaces intentionally reproduce frozen Evidence at original project-relative paths, so a copied root `CONTEXT.src.md` inside `handoffs/STEP-04-structure` was incorrectly discovered as a second live Node with the same stable Node ID.

Shared Node discovery now excludes every subtree identified by the Semantic Handoff control directory `.contextcanon-handoff`. The rule is marker-based rather than tied to the default `contextcanon-onboarding` directory name, so custom onboarding workspace locations remain safe. Regression coverage includes both a copied root Node and a nested copied Node inside a handoff while ordinary project Nodes remain visible. PR #83 is the unmerged review candidate.
