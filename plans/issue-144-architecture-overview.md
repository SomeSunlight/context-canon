# ContextCanon — from context compiler to a workspace for humans and agents

**Current review (2026-12-09):** the owner accepted the Vision Preview. Start with the new [consolidated thematic target architecture](issue-144-architecture.md) for the final architecture decision, MVR breadth and implementation sequence. The following chronological overview is retained as design evidence; older next-step statements and open questions are historical where superseded. No implementation approval yet.

**Start here.** Product/architecture walkthrough, 2026-12-01. Read in 5–10 minutes, then follow links for details. This is a synthesis of the UX discussion, not a new authoritative schema or an implementation specification. The [research and decision history](issue-144-target-architecture.md) preserves detailed rationale, older alternatives and exact gates. The agreed directions and remaining choices are explicitly separated below.

## 0. Main drivers — owner direction 2026-12-05

1. **Harness-independent project memory.** All durable project knowledge, governing instructions, plans/issues, decisions, evidence, changes and learning must survive a change from Hermes to Claude Code, Copilot, a local model or a human. ContextCanon is useful without any agent or orchestrator. A future Bearly-Light / ContextBearly may consume the same portable briefs, references and results; no dependency on that product.
2. **Understandable, inspectable, deterministic.** No intelligent black box as the sole authority. Show where information comes from, why it applies, what is missing, and what to do next. Every generated value should be traceable to authoritative elements and exact revisions. LLMs may propose interpretations; explicit authority decides. Plain language and progressive disclosure are core quality criteria, not polish. Cockpit: show actionable attention on the affected object, details on demand, never hide mandatory blockers.
3. **Scale without copying.** One identity and authority per fact; relations, views, explicit selections/versions and local adaptations, not duplicate knowledge per project, role, agent or harness. Shared intent, changes, lessons and skills should reuse common origin/consumer/concretization patterns where semantics permit: local relevance/acceptance and evidence remain distinct. Hundreds of projects must not require global manual re-review or a synchronous avalanche.
4. **Open human/agent collaboration, not agent management.** A human or authorized assistant may create folders and propose new Context Nodes and portable skill guidance during work (including a long-running Hermes environment). Reuse existing onboarding, scoped authority and review; no automatic publication or permission grants. Harness-specific extensions may reference/export shared instructions; they do not become another authority. Execution, credentials, sandbox, models, schedules, worktrees, retries, merge/deploy remain external.
5. **One understandable work model.** Issue is the user-facing unit of concrete work, whether GitHub, GitHub-Local or native. Plans group/link Issues; prerequisites connect Issues; decisions may block them; results/evidence close them under policy. Do not duplicate an external Issue into a competing Task board. Authority/mapping, external ID, version, freshness, offline behavior and conflict handling must be settled in design. Sprint/wave are optional external views, not mandatory entities.

These directions refine the architecture, not a new approved schema. Overview belongs to each Context (empty/missing explicitly shown); separate navigable generated information from the exact LLM export, with provenance down to individual values. Keep change/finding records for history and audit, but primary UX is affected objects, warnings and necessary work. Source references may address an immutable file or chat segment, groups of references, and independently authored interpretations (#143). The graph remains authoritative; tree projections, recent changes, bounded predecessor/successor traversal and future query views are navigational tools.

### Interaction and work model refinement (third owner review, 2026-12-06)

- Right panel: recognizable browser-like navigation, content title and purpose, next useful action, details only on demand. Composable views remain independent. Prefer Context / Updates / Issues / Decisions, not internal terms. A future deep-link address must identify object, occurrence/revision and optionally section; visit history is UI state, not domain history.
- Change history belongs to the origin (Context and relevant object). Consumers show update needs against their own accepted baseline, link to the origin record and compare accepted vs available/proposed revision and exact delta. Pending proposal is not an accepted update. Preserve distinction between change log, current state, and archive; no duplicated facts or mandatory history entry for every read.
- Issue is the human-readable work unit (title, description, optional owner/prio and relations). A separately prepared optional Agent ticket is the harness-independent execution specification: scoped inputs, criteria, declared writes, prerequisites, review and result contract. Ticket readiness differs from Issue status, from assignment and from runtime status. Human-only Issue has no ticket. One logical authority, no mandatory second ticket board. External execution may split work privately; only promote a sub-issue when it is a durable independently relevant outcome, dependency, decision, scope or evidence. External run/subtask references and summarized progress optional, not recursive copies of execution logs. No assumption that every Issue is an agent task.
- Plan (future work/intent), State (active work, blockers, result review and recovery), Archive (finished outcomes), History (events) are related views, not separately maintained files. One reusable compact Issue card, optional details. Projection text and linked source-aware view both first-class tabs; exact export is the actual LLM input, not an editable second authority.
- Decisions show who asked, when/where and why, source and work context, clear choices and their consequences; answer/application/verification stay separate. Actor identity and relevant Context/Issue/section links need explicit domain support; no invented historical authors. Node log references decisions, not copies. Learning starts with short title, summary, status and next step; link/group candidate lessons into a follow-up Issue or explicitly propose shared guidance. Distribution is versioned and relevance-aware, not automatic copying.

Bearly source check: [Agent Workflow](https://github.com/spatialsparks/bearly-coding/blob/3ee4a78dc28d6b2b0585fdf49938fd17b94f1200/scaffold/docs/AGENT_WORKFLOW.md), [Planning](https://github.com/spatialsparks/bearly-coding/blob/3ee4a78dc28d6b2b0585fdf49938fd17b94f1200/scaffold/docs/PLANNING.md), [Story template](https://github.com/spatialsparks/bearly-coding/blob/3ee4a78dc28d6b2b0585fdf49938fd17b94f1200/scaffold/docs/board/_TEMPLATE-story.md), [Orchestration](https://github.com/spatialsparks/bearly-coding/blob/3ee4a78dc28d6b2b0585fdf49938fd17b94f1200/scaffold/docs/ORCHESTRATION.md). Sprint = owner-visible outcome/spec; story = cold-startable work unit (one agent/session/commit); wave = ready independent stories. BOARD is sole status authority; PROGRESS is restart summary; log verified waves, done archive after retro; story contains retry history. Owner decides whether planning/review findings become stories. ContextCanon adopts portable work facts and review/decision interfaces, not Bearly's mandatory sprint/wave/execution organization. Optional method views may be external. See #151–153. These are review candidates, not final schema approval.

### Context browser and shared application interface (fourth owner review, 2026-12-07)

ContextCanon should be independently useful as a read-only browser for unfamiliar projects. Address bar accepts local folder/package, repository URL or stable Context/object address. Library is a catalog/start page; history/favorites are navigation state, not domain nodes. Composable lenses remain. Opening never creates an import, grants trust, changes a pin, or executes remote instructions. Distinguish logical identity, exact revision/package digest, location/mirrors, and object/section addresses; branch URLs resolve to exact revisions. Keep accepted old revisions alongside newly browsed snapshots. Show missing/unavailable/stale state explicitly; no central registry requirement. Lazy loading and immutable caches; local paths remain local and private. No implicit credential forwarding or network access from untrusted document links.

One shared typed Application API/service owns read and authorized write semantics; GUI, CLI, optional MCP and local HTTP are adapters, not parallel implementations. CLI human-readable by default and versioned JSON for machines; discoverable commands for open/resolve, overview, search, get, neighbors, compare, render, issue/decision/lesson, propose/validate/apply; explicit paging, revision and scope, structured errors. HTTP is a possible GUI transport, MCP an optional harness adapter over the same operations, not the mandatory core. Offline Markdown remains portable without any API. No requirement for every GUI preference (history, pixels) to be a machine operation. Writes require explicit authority, revision preconditions, validation and auditable result. Sandbox and network access are external enforcement. Exact address grammar, transport/versioning and resolver/security contract are design candidates, not implemented or approved here.

### Personal Workspace and native browser (fifth owner review, 2026-12-07)

Supersedes the earlier simulated address bar and browser history design: ContextCanon is a web application in the user's existing browser. Use real application routes (object, revision/occurrence and section as required), browser back/forward, bookmarks, tabs and history. No duplicate Last visited or navigation chrome inside object documents. Keep meaningful domain links (origin, inheritance, references, decisions, dependencies). Describe relationships relative to the focused Context, with technical endpoint binding/digest/provenance and verification details on demand. A declared import is not independent proof of the accepted package.

**Workspace is a user-owned discovery and viewing scope, not a domain Context.** A personal configuration registers explicitly selected repository locations (local/remote, GitHub, Bitbucket, intranet), single Contexts/packages, and local directory roots eligible for recursive discovery. ContextCanon's standard library is offered by default. Library is the application view for managing sources, viewing discovered entries, adding/removing selections and opening Contexts. No global registry is required; no automatic network-wide search. Local recursive discovery must be bounded to authorized roots, handle symlinks, duplicates, nested repos and inaccessible entries explicitly, and keep private locators/credentials local. Resolve canonical identity plus exact revision, allow multiple locations and revisions, do not silently choose among conflicts. Separate source registration, discovered entries and user selection/exclusion (a removal must not be undone by refresh); remove source/unselect must never delete project files, change imports/pins or grant execution/write authority. Linked dependencies remain inspectable subject to availability/authorization; not-in-workspace is not deleted or forbidden. Persist the personal configuration outside project domain truth; storage/profile, refresh policy, multi-workspace support and route identity are open design questions. API/CLI should expose discovery and workspace management using explicit user scope; project commands retain explicit project context. No new domain graph engine required. Library and workspace selection in the preview are session-only; unknown sources are not scanned. Fragment routes demonstrate native browser history; production URL design and real resolver remain open.

### Shared guidance, source reader and self-hosting (sixth owner review, 2026-12-07)

The owner values intuitive interaction and is deliberately extending vision review before architecture approval; this invests in unambiguous requirements for later mostly autonomous coherent implementation blocks. Preserve the simple CONTEXT.src.md → CONTEXT.md path and support ordinary chat-mode work (durable checkpoints, explicit owner review after bounded work, no mandatory agent orchestration) as fully as optional external Bearly-Light. Prototype is disposable evidence, not production UI implementation.

**Process Guidance (#155).** A common versioned descriptive catalog defines a process family, state identity/meaning, illustrative or valid transition paths, required actions, prerequisite checks, authority, links and unknown/unavailable explanations. Object-specific guidance combines these descriptions with current authoritative state and dependency queries, identifies completed/missing steps and links to the actual objects/operations. GUI offers status-adjacent help accessible via click/keyboard, with a compact diagram, definitions and next steps. CLI/API/MCP expose equivalent structured guidance to an LLM; use stable codes, not UI labels as machine keys. Do not infer or execute transitions from documentation, introduce a workflow DSL, or build a parallel policy engine. Domain commands validate state/revision/permissions independently; distinguish illustrative paths from exhaustive valid transitions and manual actions from executable actions. Avoid promises that cannot be fulfilled when an external provider is unavailable. Issue status, ticket readiness and runtime status remain different.

**Sources, excerpts and interpretations (#143).** Preserve the original immutable representation (identity/hash, acquisition, retention and access). Optional rendered representations (HTML/text, PDF, chat message tree, etc.) have their own identity/version and explicit correspondence to original anchors; conversion is not equivalent to the original. Excerpt is a typed reference to an exact source revision and representation/selector, not copied normative text. Start with exact text quote plus position/message IDs and context; PDF page coordinates, HTML element selectors, media intervals and other formats may use additional adapters. Verify selectors against the representation, surface unresolved/ambiguous anchors and do not silently re-anchor. A source group is a collection of excerpt references; interpretation is separately authored/versioned, potentially Markdown, with multiple source links and independent status. Rules, issues and decisions can reference the interpretation and/or original excerpts; promotion remains explicit. No PDF-only restriction or compulsory conversion; use simple text/HTML as the first candidate, PDF reader as a later optional adapter. Rendering/selection adapters can be external/plugins if useful, but identity, access, anchoring/provenance, validation and relation semantics belong to the core. Do not execute embedded instructions or fetch remote content automatically; confidential originals and quotes stay outside Git unless explicitly authorized. The current preview uses illustrative plaintext paragraphs only and deliberately does not claim real security policy or real chat transcript.

**GUI Context (#154).** A separate [candidate GUI Context](vision-contexts/gui/CONTEXT.src.candidate.md) and [GUI architecture](vision-contexts/gui/docs/architecture.md) capture owner-facing design rules and component seams. Candidate exists in research, not as an active compiler Node or normative import. Its proposed parent and ownership are subject to review; do not alter accepted root packages. The preview includes the candidate and exact draft source text.

**Self-hosting (#156).** Next disposable fixture: ContextCanon itself, retaining Dispatcher example. Use actual Framework Development, Foundation, Development Workflow, Gateway and repo PLAN/STATE at explicit commits; add candidate scoped GUI and other independently justified Contexts, with clear draft/accepted distinctions. Use product-level issue(s) and child implementation/design issues, linking existing #143/#151–155 rather than copying them. Proposed contexts: GUI, shared Application API/CLI/MCP, graph/revisions/compilation, Workspace/discovery, process guidance, sources/interpretations, work/change/learning. Review whether each merits a stable Node vs a Topic/resource; never make the responsibility tree a normative Parent graph automatically. Keep plan/state/history scoped, exact issue authority, explicit review and portable handoff. The first slice should support chat-mode development and generate/review candidate Context files, with existing compiler or a disposable renderer as appropriate; do not publish unapproved packages, migrate data, or start production/MVR. Full self-hosting fixture remains next round.

### Seventh owner review — self-hosting and quiet contextual explanations (2026-12-07)

Owner completed Phase 1 review on 2026-12-07; no final architecture approval. Phase 2 self-hosting first slice now available in Library → ContextCanon Framework Development. Accepted package evidence at `5224bc17636c59209a23d62147bd1197baf2a9fd`, research documents at `2a5f849471bf56f4d38cc26f2a98ac5b50f8ea2f`, actual Issues #143/#144/#149/#151–156. Distinguish actual GitHub state from readiness; parent/dependency design links are proposed, not external truth. Gateway Topic routes to Framework Development, whose two accepted Parents are verified against frozen manifests. GUI is a draft, other responsibilities remain design areas pending owner review. Quiet information disclosure replaces question marks in status help. Dedicated previous-head browser smoke green; new-head browser verification pending. No production changes, publication, migration or merge.

Use one neutral information disclosure component for explanations across the GUI, not question marks or action-menu ellipses. Status text remains dominant, with restrained semantic color and optional single dot; no mandatory information hidden inside help. Hover/focus gives a short label; click or keyboard opens shared descriptive guidance. A friendly Professor may appear inside explanatory content, not repeated as row decoration. See [Carbon toggletip](https://www.carbondesignsystem.com/building-blocks/core/components/toggletip/guidelines). The first self-hosting slice is source-backed, not a migration or completed new data model. [Evidence and boundaries](issue-156-self-hosting-fixture.md).

### Bearly coverage checkpoint (pinned practitioner analysis #148)

| Capability | Vision status after second review |
| --- | --- |
| Cold-start task brief, explicit prerequisites, scope/overlap, blocked/ready | Playable; exact external adapter and portable contract not implemented |
| Owner questions, answer vs applied; handoff, stale/duplicate result | Playable |
| Independent specification/standards review; explicit acceptance | Playable mock evidence, not external verification |
| Retrospective and promotion | Playable local draft; general cross-project lesson/skill distribution only sketched |
| Skill authoring from versioned sources, new Contexts on demand | Source/interpretation example only; portable authoring/export and onboarding flow outstanding |
| Context budget/quality, Inspector, project review, retry history, parked/rejected choices | Partial or not shown; retain P1/P2 and bounded P0 requirements from #148; no runtime telemetry claims |
| Work authority, GitHub/GitHub-Local, issue sync | UI naming aligned; authority/mapping not implemented |
| Execution coordination, agents, worktrees, waves, autopilot, commands, deployment | Deliberately outside ContextCanon; optional external layer |

Reference: [PR #148 demand §8](https://github.com/SomeSunlight/context-canon/blob/research/144-product-priorities/plans/issue-144-product-priorities.md#8-multi-assistant-outlook--knowledge-infrastructure-not-orchestration), [pinned practitioner analysis](https://github.com/SomeSunlight/context-canon/blob/research/144-product-priorities/plans/issue-144-practitioner-outlook.md), [Bearly README](https://github.com/spatialsparks/bearly-coding/blob/3ee4a78dc28d6b2b0585fdf49938fd17b94f1200/README.md). Full feature parity is not claimed; architectural seams and open questions remain to be approved before MVR. Follow-ups: [#151 one Issue model](https://github.com/SomeSunlight/context-canon/issues/151), [#152 shared learning and portable skills](https://github.com/SomeSunlight/context-canon/issues/152), [#153 cockpit and traceability](https://github.com/SomeSunlight/context-canon/issues/153). Existing [#143](https://github.com/SomeSunlight/context-canon/issues/143) remains the original-source/interpretation design.

## 1. The product in one picture

ContextCanon already gives any harness an excellent, readable, offline CONTEXT.md. Keep that strength. Make authoring and navigation dramatically simpler, and make the administration of changes proportional to their importance.

```mermaid
flowchart TB
    H[Human] --> A[Shared application interface]
    L[Any agent or IDE] --> A
    A --> C[ContextCanon core: authoring, composition, navigation]
    C --> D[Dependency Core: identities and typed edges]
    C --> S[Snapshot Engine: exact objects and availability]
    T[Optional Artifact Tracker] --> D
    M[Optional Change Management Engine] --> D
    M --> C
    M -. when enabled .-> T
    C --> O[Official CONTEXT.md and resources]
    S --> F[Local files and Git]
```

Five logical responsibilities, one product/repository initially. The Application API is an adapter-facing seam, not a sixth independent engine. Knowledge belongs to the project, not to an LLM or its harness. Kiro/Copilot/local agents can consume deterministic context (future export adapters are possibilities, not MVR commitments). See [0A–0C](issue-144-target-architecture.md#0a-owner-approved-internal-separation-and-staged-transition-2026-11-28) for boundaries, determinism, storage and governance.

## 2. Start with the useful core, add management only where needed

| Capability | Core (Light) | Change awareness | Governance |
| --- | --- | --- | --- |
| Author, navigate, compose rules and imports | Yes | Yes | Yes |
| Optional artifact links | Yes | Yes | Yes |
| Exact available current import binding when required | Yes | Yes | Yes |
| Compare against confirmed observations, show potential impact | — | Yes | Yes |
| Assess findings and coordinate actions | — | Yes | Yes |
| Policy-bound acceptance, validation, exceptions | Only existing/applicable mandatory obligations | As required | Yes |

Core is not a separate edition. Management is activated progressively where useful and policy permits. **Management policy and presentation are independent:** an actively governed project can still have an uncluttered Authoring view. Hidden details never hide a mandatory blocker or weaken applicable rules. Do not silently relax existing Parent acceptance on conversion.

Git history, immutable snapshots and business decision history are different things. Keep exact currently needed accepted closures available offline; different consumers may need different revisions. No obligatory live collection of every historical version, global database or server. Verify exact historical recovery from reachable Git/verified archival bytes before any retirement. A digest alone cannot reproduce missing content.

## 3. One working surface: navigator and editor

The user's preferred layout is IDE-like: left edits/navigates the graph; right edits/inspects the selected object or relationship. A tree is a projection of a graph, not its data model. The same node can appear along several paths (diamonds), possibly at different accepted revisions.

```text
ContextCanon | Workspace: Development | Search: sandbox
[Project] [Imports] [Consumers] [Artifacts] [Impact] [Changes]
┌──────────────────────────────┬─────────────────────────────────┐
│ Llama Dispatcher             │ Development Workflow · DW       │
│ ├─ GitHub                    │ [Overview] [Content] [Links]    │
│ │  └─ Development Workflow* │                                 │
│ ├─ Dispatcher Code           │ Rules                           │
│ └─ Defaults                  │   #17 Recovery-critical knowledge│
│                              │   #18 ...                       │
│ Library / external scopes    │ [+ Rule] [+ Recommendation]      │
│ * selected occurrence        │ [Preview] [Apply]                │
└──────────────────────────────┴─────────────────────────────────┘
Authoring view                   Open changes: 2 (example only)
```

Use actual Llama Dispatcher topology as a guide: root accepts GitHub 0.1.9-draft, which reaches Development Workflow 0.3.8-draft; Dispatcher Code and Defaults accept root 0.1.4-draft (observed during research; refresh before actual tests). Newer available versions are not automatically accepted. Foundation is independent, not implicitly imported by Development Workflow. In an illustrative diamond a second import may reach another Development Workflow revision: preserve path and revision context, report ambiguity, never arbitrarily pick one.

Selecting an edge shows its origin, kind (Parent, Reference, artifact dependency), scope, binding/availability and relevant policy. Adding/removing links previews implications before applying; no blind drag/drop approval. Search, keyboard operations, back/forward navigation, adjustable panels, lazy tree expansion, virtual scrolling and multiple editors should make this usable as a daily tool. Show known consumers and coverage, never pretend to know the whole world. Normative cycles are rejected; artifact cycles may be displayed without infinite traversal. #124 Project Map is a separate generated non-inherited navigation projection, not normative content.

### Generic editor, not a universal form builder

Schema supplies types/constraints; small UI metadata selects text, Markdown, list, object, reference, file and specialized editors. Domain commands supply meaning (override, add parent, accept, validate). Start with a quick title and text entry; optional fields and governance appear only when useful. Direct Hdez editing must remain possible. Preserve original read-only chat/meeting/policy material independently of editable interpretations; explicit promotion, privacy and provenance (#143).

### Human addresses: a common language

Example (illustrative numbers, not current IDs): “Apply DW#17 with F#3 and local decision #5.” Clicking the reference opens the object and relevant revision. Typing DW# opens deterministic completion across available scoped objects. Copy a short or qualified address. Machine-significant links bind canonical Node/element identity and exact revision where required; ordinary Markdown and GitHub issue references must not be accidentally interpreted as Context links.

Prefer stable per-Node numbering shared across element types; alternative typed namespaces remain open. Never renumber on reorder or reuse a published number. Explicit aliases, transitive/diamond resolution, legacy ID mapping and concurrent offline allocation/collision handling are essential. New Questions, Decisions, FAQ and Actions reuse identity/addressing without becoming normative Rules automatically. The full candidate contract is in [0E](issue-144-target-architecture.md#0e-human-readable-element-addresses-and-deterministic-identity-resolution-new-owner-requirement-design-candidate-2026-12-01).

```mermaid
flowchart LR
    Q["#31 Question"] --> D["#36 Decision"]
    D --> R["#37 Rule"]
    R --> A["#42 Action"]
```

Illustrative relationship sequence, not a mandatory lifecycle.

## 4. Human and agent share the same operations

```mermaid
flowchart TB
    B[Browser UI] --> H[Local HTTP adapter]
    A[Agent] --> J[CLI and JSON]
    P[Python client] --> API[Typed Application API]
    H --> API
    J --> API
    M[Optional MCP adapter] --> API
    API --> E[Deterministic engines]
    E <--> F[Authoritative Hdez and project files]
    X[External editor] --> F
    F -. invalidation .-> B
```

Trial candidates: Python/Pydantic, FastAPI/OpenAPI, React/TypeScript/Vite, TanStack Virtual, CodeMirror; React Flow optional. Browser is optional, no permanent service or Node.js runtime required for ordinary headless use; packaged UI can be explored. Tauri and MCP later if useful. API supports scoped queries, preview and controlled commands with expected revisions; no frontend-only domain semantics. File watcher invalidation is not business change management. If an agent changes the same rule while a human edits, reject stale controlled writes and offer reload/diff; atomic file replacement and cooperating locks do not guarantee arbitrary external-writer transactions. Use separate worktrees for stronger coordination. Loopback alone is not security; authorize workspace/operations, authenticate local API, validate origin and render untrusted content safely. No unrestricted file access.

Illustrative calls (not existing commands):
```sh
contextcanon graph imports github --depth 3 --json
contextcanon node show development-workflow --json
contextcanon command preview --file proposal.json
contextcanon command apply --file proposal.json
```
Server-side bounded traversal, lazy content, rebuildable indexes, virtualized display. Benchmark rather than guess; 100/1,000/10,000 synthetic nodes are potential later stress fixtures.

## 5. From information to changes, without avalanches

### Example A — optional document dependency

Hello World Extended: P1/parameters.csv defines parameters; F1/parameter-ui.md and developer-spec.md consume definitions (proposed explicit edges, not already modeled). A change to default language en -> de may matter to one or both; a description-only edit might not matter; a string -> boolean type change needs review of editor and validation. No automatic semantic conclusions.

```mermaid
flowchart TB
    P[parameters.csv] --> UI[parameter-ui.md]
    P --> DS[developer-spec.md]
    P -. observed change .-> F[Potential findings]
    F --> A[Scoped review or adaptation]
```

Core: navigate links only. Awareness: compare exact known checkpoint and show potential findings. Governance: applicable verification/closure requirements. Default whole-file identity; narrower deterministic projection (e.g. selected CSV columns) only when explicitly meaningful and versioned. Parse failure = unknown, not no impact.

### Example B — benign versus critical propagation

Actual #121 troubleshooting edit caused eight approval edges and 128 changed paths (owner-observed; exact paired replay still outstanding). Reduce unnecessary approval work when policy and relevant export identity allow; keep independent obligations. #141 measured a *different* physical storage workload, not proof that semantic approvals are reduced. See [storage research PR #142](https://github.com/SomeSunlight/context-canon/pull/142).

Hypothetical critical sandbox security rule: no productive provider credentials stored inside an agent sandbox. A new revision S42 affects modeled scopes; confirm received/accepted, applicability, implementation, evidence and authorized exceptions separately. Verification of implementation I1 does not verify I2; old evidence remains historical, current compliance can become unknown. Acceptance timing vs complete validation remains an explicit #121 decision.

```mermaid
flowchart LR
    C[Source change] --> F1[Finding A]
    C --> F2[Finding B]
    F1 --> A[Shared scoped action]
    F2 --> A
    A --> E[Revision-bound evidence]
    E --> G[Policy-defined closure]
```

One change can generate many findings and zero or a few actions. Shared actions do not erase separate obligations. Freeze work scope and exact inputs; expose overlapping write sets (e.g. two proposed edits to proxy.yaml); deliberately re-scope when S43 arrives; no automatic LLM dispatch or scheduler. Reports upstream only to authorized recipients, with coverage, source revision and evidence freshness. Unknown is not compliant. See [0C](issue-144-target-architecture.md#0c-owner-approved-deterministic-change-architecture-and-ux-first-research-gate-2026-11-29).

## 6. Plan intended changes as well as observed ones

```mermaid
flowchart TB
    I[Development intent at owner Node] --> C1[Local concretization A]
    I --> C2[Local concretization B]
    C1 --> A[Shared action]
    C2 --> A
    A --> E[Result and evidence]
    E --> P[Aggregated progress]
    P --> V[PLAN / STATE / Cockpit / JSON]
```

Intent stays at origin; linked concretization moves downward, verified progress aggregates upward. Never copy the intent into every child or make progress part of normative Context hashes. Same mechanism can coordinate proactive and reactive work. PLAN/STATE become optional read-only projections when structured authoritative planning is ready. Until then, retain manual recovery records, including for other projects that do not use Change Management. No competing authority. See [0D](issue-144-target-architecture.md#0d-core-first-ux-and-owner-approved-delivery-strategy-2026-12-01) and [#146](https://github.com/SomeSunlight/context-canon/issues/146).

## 7. Delivery: a large user-visible step, many small engineering steps

```mermaid
flowchart LR
    T[Technology trial] --> U[UX vision trial]
    U --> R[Architecture review / approval]
    R --> I[Incremental Track: MVR]
    I --> C[Conventional RC review]
    C --> P[Real project pilot]
```

Conventional review before/after implementation; only MVR development uses Incremental Track. Existing main stays usable. Bounded recoverable increments, focused automated checks and short owner reviews, not repeated incomplete product adoption. Escalate real changes to architecture/scope and unresolved risks. Final exact-head gate and explicit owner merge/pilot authorization remain.

**Minimum Viable Replacement:** retain the existing product's semantics (including update/acceptance, Rules, Parents/References, overrides/removes, Topics/Resources, identity/provenance, conflicts, exact bindings, offline operation and all 12 onboarding steps). Early converter/importer and repeated real-project comparisons: regenerated approximately equivalent CONTEXT.src.md AND effective CONTEXT.md; separate exact historical recovery test. New Hdez authoring, basic navigator/editor and API/CLI. Use existing tested algorithms as appropriate. No permanent dual authority or forced re-onboarding. Owner tests meaningful differences and real ergonomics, not every button. Candidate fixtures: ContextCanon, Llama Dispatcher, ai-workstation, Hello World Extended. Later enhancements (full new management/governance, structured planning, artifact coverage, chat import, MCP, desktop and remote) are not required just because they are attractive.

## 8. Decisions and what is deliberately still open

| Status | Topic |
| --- | --- |
| Agreed | Five logical components, deterministic core, decentralized Hdez, current exact accepted bindings and verified history recovery |
| Agreed | Delivery course: technology trial, UX vision trial, final architecture review, incremental MVR, conventional RC/pilot |
| Required | Human-readable stable addresses; preserve legacy technical identities |
| Proposed for trial | Specific UI/toolchain, YAML representation, local number sequence and reference syntax, generic editor details |
| Still open | Acceptance vs final verification policy (#121), precise schema/format and storage, migration/rollback details, exact performance and MVR scope |
| Deferred | Broader planning replacement, full artifact/change/governance expansion, remote reporting, additional harness exporters |

**Next (owner decision 2026-12-02):** [UX vision trial](issue-144-ux-trial.md) and [working glossary](issue-144-glossary.md), following the successful [technology trial](issue-144-technology-trial.md). UX informs the final architecture review; no MVR until explicit architecture and scope approval. The historical study remains evidence, including superseded delivery assumptions. No production migration yet.
