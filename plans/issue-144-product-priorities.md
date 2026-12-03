# ContextCanon — product inventory, demand and priorities

**2026-12-03 · Issue #144 · First priority recommendation for owner review.** Independent of the technology/UX trial. The owner's agreement covers the graph terminology in the [working glossary](issue-144-glossary.md); priorities and import-policy refinements below are proposals, not implementation authorization. Preserve existing semantics until consciously changed. English repository documentation, as in the existing project. No runtime, onboarding redesign, migration, or final architecture decision.

## 1. Product position

ContextCanon Light is first a pleasant, durable place to **author, maintain, find and have project knowledge**. It is already valuable: point a human or LLM at a project directory, state a task, and let the compact accepted Context explain what applies and where to read more. The owner reports this works across projects and is enormously useful for subsequent development. Knowledge distribution supports that experience; it is not the entire product.

ContextCanon then helps maintain consistency between independently evolving knowledge and artifacts, **only to the extent useful to the owner**. Child Nodes have their own work, priorities, and autonomy. A Parent is not the Child's project manager. New upstream guidance should help today's work, not repeatedly interrupt it or automatically replace its backlog. Strict obligations remain available when justified and authorized.

Positioning: knowledge IDE and deterministic context/dependency maintenance for humans and arbitrary LLM harnesses, local-first and usable without GUI/server. Not a general project-management platform, universal enterprise compliance system, graph database product, or autonomous agent orchestrator. Preserve Git, Issues, PRs, tests and project ownership. Reuse those systems rather than duplicating them. ContextCanon Light must remain valuable without optional tracking.

## 2. Evidence and limits

Baseline: accepted ContextCanon main `5224bc17636c59209a23d62147bd1197baf2a9fd`; PR #145 accepted, #142 storage research accepted as evidence only. Read [README](../README.md), [Gateway](../CONTEXT.src.md), [Foundation](../nodes/library/foundation/CONTEXT.src.md), [Framework Development](../nodes/internal/framework-development/CONTEXT.src.md), [Development Workflow](../nodes/library/development-workflow/CONTEXT.src.md), [GitHub](../nodes/library/github/CONTEXT.src.md), [GitHub Local](../nodes/library/github-local/CONTEXT.src.md), [CLI](../docs/cli.md), [maintenance](../docs/maintenance.md), [onboarding](../docs/onboarding.md), [versions](../docs/node-versions.md), [propagation review](../docs/propagation-review.md), [backlog](backlog.md), and [architecture research](issue-144-target-architecture.md). Read issue descriptions #26, #88, #110, #117, #121, #123, #124, #135, #139, #141, #143, #144, #146. Open issue status does not imply absence of existing implementation; historical backlog is not current telemetry.

Real evidence:
- Owner report in today's design discussion: repeatedly used folder + wish, defined context in each project, onboarding proven; Markdown and repeated change administration painful. Prior owner review of #147: realistic Llama Dispatcher UI improves comprehension, knowledge-first visual hierarchy useful. These are qualitative reports, not quantified usability results.
- [Llama Dispatcher accepted Context](https://github.com/SomeSunlight/Llama_Dispatcher/blob/9b3ede3ce209f81d72c5db16b798add6424eefde/CONTEXT.md): GitHub Parent provides transitive Development Workflow; [local rules](https://github.com/SomeSunlight/Llama_Dispatcher/blob/9b3ede3ce209f81d72c5db16b798add6424eefde/CONTEXT.src.md) and [Dispatcher Code](https://github.com/SomeSunlight/Llama_Dispatcher/blob/9b3ede3ce209f81d72c5db16b798add6424eefde/src/CONTEXT.src.md) keep domain configuration, privacy, API and database constraints. Defaults is an actual Child, not a synthetic alternative provider. The available Context is demonstrable; compliance of every rule is not.
- [ai-workstation](https://github.com/SomeSunlight/ai-workstation/blob/f5cf787482002dfa0e8361b94f3374021d686464/CONTEXT.src.md): nine local Context Nodes at inspected main f5cf787; root includes secret handling, agent mutation boundaries and operational conventions. [#121](https://github.com/SomeSunlight/context-canon/issues/121) records 8 Parent→Child reviews and 128 changed repository files for a routine troubleshooting update. [#139](https://github.com/SomeSunlight/context-canon/issues/139) / [#141](https://github.com/SomeSunlight/context-canon/issues/141) record 82 changed paths and +9,198/-101 lines in #137 for one optional best practice, 55 history paths. Semantic interruption and physical churn are separate costs. The numbers refer to specific historical cases, not current performance measurements.
- [#88](https://github.com/SomeSunlight/context-canon/issues/88) real diamond conflict; [#110](https://github.com/SomeSunlight/context-canon/issues/110) real Resource move/propagation failure; [#117](https://github.com/SomeSunlight/context-canon/issues/117) real Windows→WSL onboarding recovery gap; [#123](https://github.com/SomeSunlight/context-canon/issues/123) real Llama Dispatcher locator/pin confusion. These establish need for capabilities, not for the precise present-day mechanics.

Evidence labels below: **U** = owner-observed use/benefit or concrete case; **I** = documented implemented capability, actual frequency/benefit not established; **P** = proposed/future capability. Mixed labels are intentional. No exhaustive command execution, usage analytics, full issue-history audit or survey of every onboarded project was performed. Absence of observed use is not proof of non-use.

## 3. Existing capability inventory

| Capability / process | Evidence | Recommendation |
| --- | --- | --- |
| Enter folder; consume compact Official Context offline with arbitrary harness | U | P0 preserve exactly the successful experience; no server required |
| Local Overview, State, Rules and rationale; Topics with Required/Optional Resources and scoped Context targets | U/I | P0 knowledge-first; local State remains local; compact entry and progressive disclosure |
| Compose reusable Parents, local informational References, local Delta; stable identities | U | P0 preserve meaning and provenance; simplify authoring and evolve policy deliberately |
| Overrides/Removes, multiple unordered Parents, conflict detection | I/U (diamond #88) | P0 compatibility and explicit exceptions; frequency of overrides/removes unknown; no automatic precedence |
| Inspect/update reusable Sources; exact pins separate from discovery locator; local/offline package recovery | U (#123) | P0 preserve reproducibility, one obvious authoring operation; hide transport details |
| Guided downstream review, status, explicit accept, --all/--yes, version increment | U (benefit for critical cases, cost #121/#139/#26) | P0 redesign routine experience, not delete strict capability; --yes is not a policy |
| Resource list/register/move/reconcile, exact-hash rename hints, closure and links | U (#110) | P0 retain safe legacy Resource identity/rename and links; ordinary files require no registration |
| Build/check/diff, generated packages/adapters (AGENTS/Goose), version provenance/check | I/U | P0 retain deterministic integrity and harness interoperability; background where safe; surface meaningful failures |
| Versions list, exact retained publications, migration and recovery | U (#107/#141), historical browsing I | P0 exact current accepted and recoverable required history; remove routine duplicate copies/IDE noise after parity proof; rich history UI later |
| Structured onboarding stages 1–12: tidy, inventory/review, Evidence freeze, LLM structure, review, materialize, reusable selection, LLM placement, validation, split review, preview, explicit publication | U (#117, owner) | P0 preserve all twelve steps and trust/recovery; replace Markdown-specific seams only; no UX/graph redesign |
| Onboarding handoffs, frozen evidence, validation, reset/migration, storage/recovery | U/I | P0 retain safety and existing promises, #117 closure obligations separate; no expansion |
| CLI direct author rule/topic, source/config tools and compatibility normalization | I | P0 supported semantic workflows, not necessarily every old flag forever; migration/compatibility decision explicit |
| Development Workflow, GitHub and GitHub Local reusable Context | U/I | P0 reuse existing Issues/PLAN/STATE/PR discipline and provider choice; no parallel PM |
| Version history UI, technical digest views, low-level manual carrier commands | I | Keep available for diagnosis/recovery; do not give prime UI space; verify actual need before further feature work |

**Do not confuse capability with implementation:** legacy Markdown grammar, repeated authoring scaffolding, copied full histories and manual command sequences are not product promises. Preserve canonical meaning, identities, authority, safety, supported operator journeys and reproducibility. Replace implementation where useful. No feature removal merely because usage evidence is incomplete.

## 4. First priorities — what to build, and what not to build

P0 = replacement gate (must solve before adopting the replacement); P1 = first optional valuable extension after P0 or bounded architecture proof before P0 completion, not a blanket production mandate; P2 = later if concrete use; P3 = not on committed roadmap. Priorities are product priorities, not sprint sequence or issue severity. Prove P1 architecture early where it could change the P0 model. Existing legacy capability is not dropped by deferring its richer successor.

| Process / use case | Priority | Product decision / exit criterion |
| --- | --- | --- |
| Knowledge authoring and retrieval | P0 | Readable long document + targeted edits; sparse administrative fields; stable short addresses; structured authority replaces machine-significant Markdown (#123); generated CONTEXT.md read-only; direct file/API/CLI/GUI consistency |
| Knowledge distribution | P0 | Convenient current useful guidance, bounded export, exact accepted/observed distinction; retain strict governed mode; no repeated routine per-edge decisions; compatible scoped updates |
| Navigation and modelling existing Context | P0 | Coherent graph projections for Context Nodes, Rules, references and physical folders/files; distinguish ownership, imports, and navigation; standard UI; no mandatory graph configuration |
| Safe replacement and preservation | P0 | All existing semantic/identity/harness behavior and full onboarding; converter/importer, exact accepted/history recovery, rollback and real-project parity; solve physical amplification (#135/#141), not just nicer buttons |
| Change discovery for Context imports | P0 | Deterministic comparison of relevant content, explain actual vs candidate/unknown, no cascading dirty merely from a status or unrelated byte change; enough incoming overview to support distribution |
| Context acceptance / exception / conflict | P0 | Existing strict behavior remains available; owner-defined low-friction policy for routine updates, preserve scoped exceptions and exact binds; coherent diamond handling (#88); no default new per-rule attestations |
| Dependency modelling for selected artifacts | P1 | Minimal optional typed relations, whole file and stable on-demand section anchors, cross-Node if needed; no every-file inventory obligation. Demonstrate real spec/code/test/doc relationships, exact relevant revisions |
| Impact assessment for artifact changes | P1 | Findings, not guessed failures; assess one relevant section, deduplicate, stop propagation where relevant export unchanged, explicitly report unresolved anchors. No automatic downstream work from mere reachability |
| Reactive change management / grouping | P1 | Group related actionable findings, preserve separate closure and evidence, local prioritization and existing Issue references; no mandatory work package per change |
| Proactive change planning | P1 bounded proof / P2 broad planning | Intent at origin, local concretization only where useful, Child chooses priorities; show status/overlap. Use existing Issue/PLAN/STATE first; no separate project-management database |
| Compliance / verification | P0 strict acceptance retained; P1 optional implementation evidence | Critical requirements: distinguish receipt, applicability, acceptance, implemented, verified, exception, evidence revision; do not manufacture compliance. No enterprise audit suite |
| Personal comments, review comments, authoring history | P1 | Light unobtrusive notes/history, revision context, optional local retention, separate from normative exports; full collaborative threaded review P2 |
| Variant selection, supersession | P1 bounded / P2 broader | One selected authoritative example where needed, alternatives on demand; do not duplicate all files or impose universal lifecycle |
| Immutable originals / multi-fragment interpretations (#143) | P2 | Model can address fragments and several sources now; later source acquisition/privacy/retention and explicit promotion, not chat importer now |
| Full structured PLAN/STATE replacement | P2 | Only after enough proven intent/action/evidence semantics; no double authority, retain manual surfaces until explicit cutover |
| Onboarding graph UX redesign | P2 or later | Owner explicitly out-of-scope now. Existing evidence→structure→placement→review graph suggests future views, not a reason to rewrite proven flow |
| Remote discovery/reporting, desktop wrapper, additional harness integrations | P2 conditional | Concrete need, explicit authorization and availability boundaries; keep local-first |
| General workflow DSL, custom user-defined arbitrary executable edge behavior, BPMN, full PM/backlog/assignment replacement, global compliance dashboard, automatic LLM dispatcher, exhaustive dependency extraction, central service/graph DB | P3 / not planned | No demonstrated net benefit for core product; only reconsider with explicit concrete case |

### Product order within P0

1. Protect the folder-to-context contract and joyful local knowledge authoring.
2. Remove the two main obstacles to daily use: authoring/Markdown machinery and update avalanche. Neither a beautiful GUI nor a new storage engine alone suffices.
3. Preserve the proven onboarding and reproducibility/safety contracts; do not broaden them.
4. Make the UI understandable through process views and minimal graph operations. Technology remains a separate trial.
5. Demonstrate a narrow optional dependency/change case before final architecture approval, not build the entire management feature set.

## 5. Child autonomy and distribution policy (candidate, #121)

Separate **delivery, applicability, acceptance, prioritization, implementation, and verification**. Avoid one status or urgency flag representing all six. Producer intent and Consumer handling are different; mandatory policies cannot be weakened by a local preference or by assuming a patch is safe. No new obligation becomes accepted merely through discovery; no unknown is labelled compliant.

| Incoming material | Default proposed experience | Exceptional handling |
| --- | --- | --- |
| Information / examples / explanatory docs | Discover and use relevant current material with low friction under an agreed deterministic update policy; no implementation task | Exact version where needed, privacy/security boundaries |
| Best practices / recommendations / workflow guidance | Make useful changes available promptly; apply in next relevant work where authorized; LLM can propose or create an ordinary Issue if useful and within delegated scope | No automatic issue for every update; Child sets backlog priority |
| Binding requirement | Explicitly identify applicability, required decision and affected scope | Strict acceptance and implementation/evidence where required; explicit authority, exceptions and deadlines |
| Breaking/conflicting change or unknown compatibility | Visible targeted assessment, keep current accepted baseline | Coordinated review where needed; never resolve by traversal order |

A Child may explicitly choose how much information it imports and re-exports, within allowed policy. Distinguish import scope (whole Context, subset), propagation depth, applicability, and governance. Legacy Parent and Reference are familiar profiles of the candidate model, not identical or automatically reclassified. Keep legacy semantics on conversion. A new workflow recommendation may help a Child immediately as knowledge, without changing today's tasks or proving implementation. If a new requirement is genuinely urgent, urgency must be justified and governed, not inherited by default. Decisions may be grouped when scope/evidence/policy permit. Stable accepted snapshots remain reproducible even if latest-known information is also discoverable. Policy must make the current accepted effective Context unambiguous offline.

**Anti-avalanche criteria:** replay #121 and #137 examples; target no routine repeated approvals and no unnecessary new normative publications/physical history copies for irrelevant optional changes; measure actual decisions, interruptions, changed paths and bytes. Critical case: new privacy/security control must remain visible, not silently accepted or verified. A Child with local backlog can defer ordinary adaptation, without suppressing a genuinely mandatory obligation. An Issue may be created under authorized policy, not as an automatic reaction to each edge.

## 6. Logical graph and process views

See glossary. A Graph Node/Vertex is an addressable object; Context Node is one type. Candidate kinds: Context Node, Folder, File, Section/Fragment, Rule, Recommendation, Question, Decision, Resource/Link, Interpretation, Change, Intent, Finding, Action, Work Package, Evidence, Comment. Kind and producer-intent class are independent. Some vertices/edges are derived views, not stored objects. Don't require every folder/file/section be modelled.

Candidate typed relations: contains, imports, references, depends on, implements, verifies, interprets, affects, addresses, supersedes/selected, groups. Domain semantics distinct: containment is not normative inheritance; navigation link not necessarily impact dependency; grouping not copying; derived affects not evidence of actual failure. Direction is dependent→source for dependency semantics; display may invert. Only explicit significant edges trigger tracking. Scope exact source revision and relevant fragment/projection; preserve anchors across moves when reliably possible, otherwise unknown; original multi-fragment interpretation stays independent. No universal configurable semantics engine.

| Process view (candidate) | Default objects and relations | Main activity |
| --- | --- | --- |
| Knowledge | Context Nodes, imports; rules/refs on demand | Find and author useful knowledge |
| Rules / References | Context owners, selected element kinds, origin relations | Focused authoring and reuse |
| Artifacts & Dependencies | Physical folders, files, selected sections and typed relevant dependencies | Model and inspect relationships |
| Changes | Observed changes, potential findings, intended changes, grouped actions | Assess, prioritize and coordinate with Child autonomy |
| Compliance | Applicable requirements, evidence, acceptance/implementation/verification/exception | Targeted strict review only when needed |
| Graph Explorer | Explicit filters on kinds, relation types, directions, scope | Diagnostic / advanced exploration; not daily entry |

These are not six mandatory menu entries. A generic tree projection and domain commands serve task-focused views, not a generic graph administration product. Symbols indicate object type, subdued line/labels indicate relation type, color primarily attention/state. Support local expansion of additional types on demand; same occurrence may appear through multiple paths without duplicate identity. Right editor scope deferred until graph/process decisions.

## 7. Review and next gate

- Owner reviews this ranking, especially P0 vs P1, autonomy/default delivery, deferred scope and existing features of uncertain value. Record contrary evidence; do not infer absence of use from missing telemetry. Ask specifically whether overrides/removes, historical browsing, direct CLI authoring, conditional Topics and guided Source reviews have proved valuable, not as a blocker to the initial analysis.
- Next UX round: one task at a time (author a rule, adopt helpful guidance, critical update with local backlog, one section-level change/assessment and grouped action). Do not implement a new engine to make a mockup. Retain actual Llama Dispatcher and ai-workstation examples; preserve original technology/UX evidence in #147.
- Final thematic architecture approval: confirm process scope, typed relations, exact import policy, sparse granularity/anchors, authoring/contract/history separation, parity, migration, security and measurable avalanche reduction. Existing #117 and #146 remain separate obligations. No production implementation, new mandatory workflow, or merge until explicit approval.
