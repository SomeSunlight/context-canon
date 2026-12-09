# GUI architecture — design candidate for #154

Status: research only; the Vision Preview is interaction evidence, not reusable production implementation. Parent relation to Framework Development is proposed for review, not imported. Existing technology decision (local Python/FastAPI, React/TypeScript and Ant Design) remains provisional. Do not publish a Context package until the owner approves.

## User-facing surfaces

- Library: registered sources, discovery results, personal selection/exclusions, read-only/open vs explicit import. Workspace is user configuration, not domain truth.
- Scope: Current Context or All loaded Contexts, independent of composable lenses and Raw Nodes/Raw Edges. Cross-Context Issue/Decision search without knowing owner; show scope, coverage, identity, revision/occurrence, ambiguity. Hierarchical projection, multiselect and find/reveal; inherited rules before local. Plain-language relation names relative to focus.
- Rule explanation: optional plain-language text or examples linked to the exact Rule; distinct from Why and normative statement. Use secondary information disclosure. No mandatory rewrite or export bloat.
- Document: title, summary, status and action; source links, related objects and optional technical details. Decisions foreground question, requester/context and choices. Issues have optional Agent ticket. Plan/State/Archive reuse Issue cards; History is event history. Linked view and exact Markdown export are equally reachable.
- Information disclosure: one neutral outlined information icon for secondary explanations across the GUI; status remains dominant (text plus optional restrained color). Ellipsis is reserved for actions. Hover/focus identifies the control; click/keyboard opens interactive guidance; Escape dismisses and restores focus. The optional Professor illustration is deferred indefinitely; the neutral information symbol is accepted. See [Carbon toggletip](https://www.carbondesignsystem.com/building-blocks/core/components/toggletip/guidelines).
- Status help: click/focus-accessible help adjacent to statuses; shared process catalog (#155); show current state, blockers, alternative states and concrete next steps. Never change state just by reading help.
- Source reader: original/representation, marked passages, excerpt and interpretation side-by-side, link to exact source revision, multiple interpretations and promotion separately (#143). PDF/HTML/text adapters can be added without changing graph meaning.

## Component seams

Application shell/router (native browser history), Library view, Context tree/projection, shared object header, object detail registry, Markdown/file renderer, status help renderer, source reader/selector adapters, relation links, action/proposal forms. Shared visual language and keyboard semantics. Avoid one special editor per domain type where common components suffice.

Application API owns domain queries/commands, including object IDs, exact version, workspace resolution, validation, permissions and change results. GUI view model adapts responses for presentation; no client reconstruction of inheritance or policy. Fetch lazily and page/virtualize large tree sets; filters are composable view state. Local editing drafts are not accepted domain values. Explicit stale, unavailable, unknown and error states; no silent refresh of accepted baselines. Native routes identify Context, exact revision/occurrence, object/section, not internal array offsets. GUI/CLI/MCP use common semantics; presentation settings are not machine obligations.

## Acceptance evidence before implementation

Review #149/#150 vision with the owner. Test simple authoring/export, cross-Context opening, source/interpretation navigation, actual status blockers, decision apply vs answer, keyboard and back/forward, empty/unavailable data, large graph. Ensure old compiler parity remains the MVR gate. Preserve the discarded trials. The owner wants time for the vision now so future implementation can proceed in coherent, mostly independent blocks with fewer review interruptions.

## References

- [Architecture overview](https://github.com/SomeSunlight/context-canon/blob/research/149-vision-preview/plans/issue-144-architecture-overview.md)
- [Vision Preview #149](https://github.com/SomeSunlight/context-canon/issues/149), [draft PR #150](https://github.com/SomeSunlight/context-canon/pull/150)
- [GUI #154](https://github.com/SomeSunlight/context-canon/issues/154), [process help #155](https://github.com/SomeSunlight/context-canon/issues/155), [source provenance #143](https://github.com/SomeSunlight/context-canon/issues/143)

Owner accepted the current preview as sufficient on 2026-12-09; new scope/search/Raw Nodes/Raw Edges and rule explanations are production requirements, not further demo work. See [consolidated architecture](../../../issue-144-architecture.md). Candidate source deliberately uses the non-discoverable filename CONTEXT.src.candidate.md to avoid legacy build publication. The accepted preview remains a frozen snapshot of the previous candidate.
