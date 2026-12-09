# ContextCanon — working glossary

Working vocabulary for #144, expanded with owner agreement on 2026-12-03. The five foundational terms Graph Node, Context Node, Edge, View and Process are agreed terminology. Other definitions are working distinctions, not a final schema, policy or new normative rule set. See [product inventory and priorities](issue-144-product-priorities.md).

| Term | Meaning |
| --- | --- |
| Workspace | Personal registered sources, discovery and selected loaded Contexts; not a Node, directory or global registry, no normative import effect. |
| Scope | Independent selection of Current Context or All loaded Contexts for queries and views. Coverage and unavailable data are explicit; not all remote repositories. |
| Raw Nodes / Raw Edges | Complementary technical projections of addressable objects and typed relationships; independent of query scope and composable with type/edge filters. |
| Explanation | Optional plain-language explanation/example of a precise Rule, version-linked and non-normative; distinct from Why and the binding statement. |
| Issue | One concrete human work unit with declared native/local/external authority; optional Agent ticket is portable execution specification, not another Issue. |
| Graph Node / Vertex | Any addressable object in the logical graph. Prefer Object in ordinary UI prose. |
| Context Node | Stable human-owned context scope, usually rooted in a repository directory with its own Official Context; one kind of Graph Node. Physical nesting is not semantic inheritance. |
| Edge | Directed typed relationship between two Graph Nodes; its domain semantics determine its effect. |
| View | Selection/projection of objects and relations, with presentation and navigation configuration; not another authoritative graph. |
| Process | Domain workflow using and possibly changing objects/relations through domain-specific operations. |
| Process View | View adapted to a particular user task, including appropriate actions; not necessarily a formal workflow engine. |
| Perspective | Alternative view of the same graph, independent of Workspace and selection; Parents, Dependencies and Changes are early examples. |
| Occurrence | One appearance of an object or relationship in a projection, with path/revision context; not another identity. |
| Selection | One or more objects currently read/edited; does not redefine the Workspace. |
| Parent / Child | Legacy normative provider / direct consuming Context Node relationship; several Parents possible, no precedence by order. Retain as a supported semantic profile; finer import model is under review. |
| Reference | Legacy informational Context import, directly available but not inherited; distinct from general references/links between objects. |
| Import | Declared consumption of Context from a provider; today Parent or Reference, finer scope/propagation/applicability/governance under review. |
| Consumer | Known Node importing a provider, directly or transitively when explicitly qualified; not necessarily normative Child. |
| Contract / accepted binding | Exact reviewed revision and identity of material a consumer has accepted under applicable policy; not the latest live candidate. |
| Candidate | Available or proposed material/relation not yet accepted. |
| Discovery boundary | Known limit of currently loaded/available graph; further relations may be unknown. |
| Hdez | Human-defined structured authoritative authoring material; exact format remains open. |
| Official Context | Deterministic readable published Context package, including generated read-only CONTEXT.md. |
| Element | Addressable content object, e.g. Rule, Recommendation, Question, Decision, Resource. |
| Address | Human shorthand (e.g. DW#17); resolves in scope to canonical identity and exact revision where required. |
| Canonical identity | Stable machine identifier independent of name, address, location or order. |
| Producer intent (Kp) | Candidate vocabulary for intended binding requirement, recommendation or information; not finalized enum. |
| Consumer handling (Kc) | Applicable consumer policy/actions, independent of producer intent, delivery, acceptance and verified implementation. |
| Artifact | User-owned document, source, test, example or other material, optionally tracked without copying it. |
| Folder | Physical grouping, not necessarily a Context Node; no automatic normative effect. |
| File | Ordinary project or external artifact, potentially addressable at whole-file level. |
| Section / Fragment | Addressable sub-object or bounded excerpt of an artifact; stable identity/anchor as needed, not exhaustive indexing. |
| Interpretation | Independently authored and revisable understanding of one or more source excerpts, distinct from original and accepted Context. |
| Comment | Personal note or review discussion attached to an object/revision; not normally part of effective Context. |
| Authoring History | Earlier local authoring revisions for the author's use; not distributed merely because they exist. |
| Contract History | Previously accepted bindings, offers/decisions and recoverable exact material as required; distinct from authoring history. |
| Git History | Repository revision history; can recover committed material when available, not uncommitted edits or inaccessible remote objects. |
| On-demand Granularity | Address finer objects only when needed for navigation, interpretation, meaningful tracking or verification. |
| Dependency | Explicit typed relationship (e.g. consumes, implements, verifies) between objects/artifacts; not necessarily Parent. |
| Change | A revision difference or proposed change, qualified as observed or intended; not proof of impact. |
| Observed change | Deterministic difference against a known baseline, not a semantic conclusion. |
| Intent | Authored future development objective at its origin. |
| Finding | Potential impact or obligation needing assessment; not proof of a defect. |
| Action | Scoped proposed/authorized work, possibly addressing multiple findings. |
| Work package | Candidate grouping of related actions/findings/intent concretizations; not a new mandatory process. |
| Evidence | Revision-bound support for an assessment or verification; stale evidence is historical. |
| State | Derived facts about availability, acceptance, applicability, implementation or verification; do not collapse into one compliance flag. |
| Potential impact | A reachable relevant effect requiring assessment, not automatically a dirty artifact or work obligation. |
| Confirmed checkpoint | Revision-bound comparison/assessment baseline for a particular relation and relevant projection; distinct from a contract or implementation proof. |
| Local pending-change overview | Derived view of known outdated/pending material, precise source/dependent references and dispositions; not an interrupt or acceptance. |
| Edge baseline | Revision-bound checkpoint of relevant source and dependent projections; compare each endpoint independently. Acceptance and compliance checkpoints may differ. |
| Compliance baseline | Last revision-specific verified state with evidence and relevant source/dependent identities; unknown if no such evidence exists. |
| Project continuity | Ability of a human or LLM to resume work from current facts, decisions, plans, scope and next steps without old chat history. |
| Operational record | Authoritative editable fact, intent, work item, decision or evidence reference with explicit ownership; not a duplicated rendered summary. |
| Current projection | Deterministic readable view of operational records and known facts; e.g. PLAN or STATE, not a second editable authority. |
| Semantic summary | Replaceable LLM-produced synthesis of identified input revisions; can suggest grouping/archival, not silently update authoritative facts. |
| Plan History | Navigable historical planning records and summary checkpoints, separated from current work; archive is not deletion or closure of open obligations. |
| Methodology neutrality | Support different planning methods and authorities through minimal common semantics and optional views/adapters, without mandatory PLAN/STATE filenames. |
| Task context | Task-specific projection of relevant authorized knowledge, criteria, references, scope and revision facts; not a second Context Node or full chat context. |
| Task handoff | Portable brief/checkpoint enabling a fresh participant to continue a work item with explicit input and expected outcome. |
| Work scope | Declared relevant read/write and semantic contract boundary for work; advisory unless actually enforced by a runtime. |
| Assignment | Optional relation between work and a responsible participant/role; not a permanent agent folder or permission grant. |
| Execution reference | Opaque link to an external session/run/worktree/commit as appropriate; not an agent runtime managed by ContextCanon. |
| Readiness | Derived eligibility from explicit prerequisites, decisions and applicable conditions; unknown where information incomplete, not proof of safe parallel execution. |
| Blocker / owner input | Unresolved question, decision or external prerequisite with affected work; answer and application are distinct; no secrets in records. |
| Result reconciliation | Revision-aware validation and integration of a reported task outcome into current knowledge/work facts; not automatic approval or execution. |
| Lesson / knowledge promotion | Candidate insight from evidence, reviewed before promotion into durable guidance, decision, or check; no automatic normative publication. |
| Context quality feedback | Observations about relevant/missing/excessive supplied knowledge or handoff cost, distinct from runtime token accounting. |
| Deterministic operation | Explicitly specified, model-independent operation over declared inputs/revisions/policy; no inference calls, predictable results and independently testable behavior. See the seven quality goals in the product analysis. |
| Projection over duplication | Product principle: maintain a fact at its authoritative source and derive appropriate working documents/views instead of maintaining competing copies. |
| Working document | Task- or audience-specific human/machine-readable projection (Context, State, Plan, Task Brief, Review, Result, etc.); neither a mandatory filename nor a separate authority. |
| Process lens | Composable projection preset of object/edge kinds and task-relevant actions over the shared graph; can be combined with other lenses, no duplicate data. |
| Continuation brief | Generated copyable task handoff for a fresh session, with goal, exact known baseline, applicable Context, current state, scope, constraints, criteria and next step; not an assistant launch. |
| MVR | Minimum Viable Replacement preserving existing product behavior and onboarding plus the bounded useful management/work breadth in the consolidated architecture, not every advanced future capability. |

Class vs element kind, exact Kp/Kc nomenclature, contract semantics and change grouping remain open. Keep glossary in the final architecture, not just UX prose.

Current usage and authority: [consolidated architecture](issue-144-architecture.md), 2026-12-09. Preserve #147/#148 historical definitions at their exact revisions.
