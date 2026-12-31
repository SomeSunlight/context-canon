# Dependency Core and shared query API — I2 (#144)

Checkpoint 2026-12-09. Accepted architecture: [issue-144-architecture.md](issue-144-architecture.md). This is implementation evidence, not a new architecture approval, production migration, reusable Context publication, or release.

## Verified implementation

- `dependency_core.py`: generic logical ObjectId and exact OccurrenceId; typed edges, independent endpoint baselines, explicit coverage/availability, deterministic indexed traversal and ambiguity. Scope selection can use an exact owner occurrence, not just its logical identity. No Context-specific imports in the generic layer.
- `typed_workspace.py::observe`: one cooperative-lock bounded load/compile of current typed authority and its exact byte revisions. Recheck authored file revisions after compilation; fail on concurrent observed changes. This does not assert a whole-repository transaction against external editors.
- `context_graph.py`: projections from the actual typed compiler and sealed consumer packages. Current Context, local, inherited effective, accepted-parent, accepted-reference, local change, removal, resource and unresolved navigation occurrences are distinguished. Parent and Reference edges lead to exact accepted carriers; no current consumer revision is invented as its historical acceptance baseline. Required/optional Topic navigation is independent of normative inheritance. Registered Resources retain stable IDs; unregistered paths have explicitly provisional path identity. An unrecorded exact historical navigation target is unknown, not silently latest.
- `application_api.py`: shared immutable-by-interface observation/query facade. Explicit loaded coverage, exact Current Context scope, independent kind/role filters, raw Nodes/Edges, exact lookup/detail, text search, bounded navigation, known direct consumers. All loaded is declared observation coverage only. No implicit network/discovery, acceptance, or compliance inference.
- `graph_cli.py`: read-only adapter, explicit manifest, JSON output matches shared API; human text mode. CLI load progress goes to stderr before potentially long compilation. No activation or publication.

## Reproduce the query contract in an already activated disposable typed workspace

A manifest is an explicit local authorization input, not a discovery mechanism. Paths are absolute or relative to the manifest. Use a separate control and store outside each authorized disposable checkout, as required by I1. Example:

```json
{
  "schema": "contextcanon/loaded-workspaces/v1",
  "workspaces": [
    {"scope": "example", "repo": "checkout", "control": "control",
     "store": "sealed", "node_paths": [".", "nodes/example"]}
  ],
  "unavailable": [
    {"scope": "offline", "availability": "unavailable", "reason": "not accessible"}
  ]
}
```

```sh
contextcanon graph --manifest loaded.json --json contexts
contextcanon graph --manifest loaded.json nodes --kind rule --role local
contextcanon graph --manifest loaded.json edges --kind parent
contextcanon graph --manifest loaded.json search "reproducible"
contextcanon graph --manifest loaded.json lookup '<logical address or alias>'
contextcanon graph --manifest loaded.json --current '<exact occurrence address>' detail '<exact occurrence address>'
contextcanon graph --manifest loaded.json navigate '<exact occurrence address>' --direction outgoing --max-depth 3
contextcanon graph --manifest loaded.json consumers '<logical Context address>'
```

An unavailable declaration records coverage; a failed actual workspace load is an error, not a silently dropped project. Current selection must identify an exact authored occurrence. It does not change the loaded workspace membership. Historical/accepted detail is read-only. API/CLI do not activate any project.

## Evidence

Generic core: exact code head `647fe556c413e711c5732e0c7acc928f7e1e31c6`, [CI 48373080520](https://github.com/SomeSunlight/context-canon/actions/runs/48373080520). Six focused graph regressions on Linux and Windows; all I1 checks repeated green.

Context adapter and query contract: exact code head `22f428a4acda007b5bf16a08e3e6b9e681c9a829`, [CI 48376170153](https://github.com/SomeSunlight/context-canon/actions/runs/48376170153). Five new graph/API/CLI tests passed on Linux and Windows, 13 typed authority/workspace tests and six generic graph tests repeated green on both; eight storage tests, six capture tests and all five real frozen corpus cases green. 211 exact package locations and 25 typed Nodes still reproduce the independent oracle. The actual graph matches compiler local/inherited identities, direct binding identities/digests and exact Current Context membership, repeated projection stable. Aggregate across the explicitly loaded observations:

| Case | Occurrences | Edges |
| --- | ---: | ---: |
| ContextCanon | 296 | 293 |
| Llama Dispatcher | 193 | 190 |
| AI Workstation | 560 | 551 |
| AI Workstation Linux | 52 | 51 |
| #158 candidate | 299 | 296 |
| Total | 1400 | 1381 |

Baseline/candidate identities remain distinct across loaded scopes; deliberately unknown coverage stays visible. Focused tests also demonstrate provider edits leaving consumer accepted bindings untouched, informative References not becoming normative, resource ID and byte digest, scope-limited navigation, stale occurrence rejection, multi-scope ambiguity and actual CLI JSON/API parity.

## Remaining I2 work and limits

The query facade is usable against already active isolated typed workspaces, not yet a production workspace/discovery or migration interface. No live project activation. The current projection covers Context knowledge, accepted imports and Topic resource targets, not every physical file, independent artifact edge, Issue or Decision (later blocks). Consumers returns known direct imports, not global or transitive impact or compliance. Exact historical navigation endpoints without a recorded revision remain unknown. Resource paths without IDs are provisional. Topic-target edge addressing currently uses target order as an occurrence discriminator; refine to identity/intent plus duplicate handling before treating these as long-lived tracked dependency anchors. Stable readable alias registration and precise edge/projection semantics should be extended in the next slice.

Next: revision-checked domain authoring and explicit review/acceptance, exceptions, resource moves, offline closure and legacy/onboarding adapter seams. Use existing tested algorithms and preserve exact consumer bindings. Do not infer acceptance from a graph observation. Full general CI and exact-head merge gate still required; I2 not complete.


## I2 domain command and reviewed acceptance checkpoint

Code head `e08cdeee548a2615ffcd712b784f59a2739a45af`, [CI 48410827636](https://github.com/SomeSunlight/context-canon/actions/runs/48410827636): both jobs green. 26 typed authority/workspace/graph/domain tests on Linux and Windows (six new domain/acceptance and two address regressions), six generic graph tests and eight storage tests on both platforms, six capture tests and all five exact real-project cases. The real #158 isolated adoption also passes. Previous focused acceptance head `dfdfc59b` passed [CI 48410115262](https://github.com/SomeSunlight/context-canon/actions/runs/48410115262). Intermediate cancelled run 48410440699 is not the gate; final code head above passed.

- `domain_commands.py`: exact revision-checked Rule/Topic creation and editing, explicit version, scoped normative Rule override/remove/clear; normal compiler validates complete composition, including imported Rules and Resources. No exception from an informational Reference. `domain_cli.py` exposes the same operations in `contextcanon typed`, with explicit manifest scope, exact byte SHA/size and JSON result. No separate GUI authority.
- `typed_acceptance.py`: bounded local-provider review captures exact package bytes, presentation, consumer authority before/after, complete scoped observed/preview fingerprints and compiler diff in immutable evidence. Review does not modify authority. Acceptance requires explicit actor/rationale and exact review reference, recomputes stale/structural preconditions, changes one direct binding and consumer version, records the decision predecessor and seals evidence. Consumer version uses existing minimum patch bump when applicable, otherwise requires explicit distinct version. Provider version reuse for a changed package is refused. Ordinary authoring cannot switch a binding, including reverting to a previously accepted version without authorization.
- Original conversion receipt remains immutable. Current YAML is authored dependency authority; the accepted decision chain is authorization/recovery evidence and source of scoped package registrations, checked against YAML on every load. A pending marker blocks ordinary build/edit/read; explicit recover rechecks the reviewed effect, cancel restores known prior bytes, unknown bytes are never overwritten. A decision attempt and an abort receipt are retained; retry of an identical review/actor/rationale can share the same decision identity, with committed head authoritative for its final disposition. Do not interpret an abort receipt alone as the current decision state. A committed acceptance cannot be undone by initial conversion rollback.
- Topic-target edge address is based on logical endpoints, relation and duplicate occurrence discriminator rather than list index. Reorder and registered Resource external rename plus explicit locator update preserve addresses. Identical parallel targets remain a multiset, not independently stable IDs; unregistered paths remain provisional.
- Explicit manifest aliases (optional `aliases` array of `{"scope":"example","alias":"DW#17","object":"<canonical logical ObjectId>"}`) add readable addresses without guessing names or collapsing distinct occurrences. Unknown declared targets and ambiguity are explicit; aliases cannot override canonical address syntax. Current Context selection remains occurrence-bound.

### CLI examples (existing isolated activated workspace)

```sh
contextcanon typed --manifest loaded.json --scope example review nodes/child nodes/provider --expected-sha256 SHA --expected-size BYTES
contextcanon typed --manifest loaded.json --scope example accept --review-sha256 SHA --review-size BYTES --actor owner --rationale "Reviewed effect"
contextcanon typed --manifest loaded.json --scope example recover
contextcanon typed --manifest loaded.json --scope example cancel
```

Review SHA/size are returned by review; consumer authority SHA/size by graph detail. Ordinary `rule`, `topic`, `version`, `exception`, `clear-exception` commands require the current exact authority revision. Topic target JSON is explicit. Actor/rationale are supplied by the authorized operator, not cryptographically authenticated identities.

### Real #158 proof

`scripts/mvr_acceptance_parity.py` uses the exact frozen unpublished candidate commit. It advances the provider version only inside a disposable copy, verifies CCW-018 and its Topic exist upstream but not in Framework Development's effective Context, previews and explicitly accepts the exact candidate for that one consumer, reopens from disk, verifies the new Rule, Topic and Resource's original bytes and graph occurrences, checks all other Nodes' compiled artifacts unchanged and all tracked original Git blob bytes except marked legacy compatibility projections unchanged. No actual publication, cross-repository propagation, PR mutation or artifact compliance conclusion. I4 still owns the complete headless finding/implementation-verification scenario.

### Remaining I2 gates

Local-provider review/acceptance only; do not fabricate Git transport provenance for a remote candidate. Extend candidate loading/transport review, exact historical closure and existing legacy conflict/Resource move/register/reconcile/authoring/onboarding seams; test diamond conflicts through the new operations and retained version reuse rules. Physical Resource rename test above is not a transactional Resource move command. Production workspace activation, authority-aware generated links, full onboarding/cutover and exact-head merge gate remain open. Accepted state replay is bounded and cooperative, not a security boundary against a malicious filesystem writer, nor a whole-system power-loss transaction. Stale review conservatively invalidates on any change in the declared reviewed scope; narrower relevant comparison is later optimization. No live migration or publication. I2 remains active.


## I2 external candidates, conflict and Resource registration checkpoint

Exact code head `b5e08be856deb63984f71d1c42601d6235787a07`, [CI 48419037730](https://github.com/SomeSunlight/context-canon/actions/runs/48419037730): both jobs green. 34 typed/graph/domain tests (eight additional tests) on Linux and Windows, plus six generic graph and eight storage tests on both, six capture tests, five frozen corpus cases and #158 isolated adoption. Earlier Windows run 48418461818 failed only at fixture removal (read-only Git object, WinError 5); the regression now renames the upstream checkout, proves the original path unavailable and accepts/reopens from sealed bytes. Intermediate superseded runs cancelled; do not use those as passing evidence.

- `typed_candidates.py` validates an explicitly supplied immutable package directory or a clean Git checkout, using existing central source configuration and `resolve_git_package_provenance`. Git origin and Node path must match the authorized transport, exact commit and regular file blob identities are observed, and exact committed bytes (not checkout newline/filter transformations) are read. Complete package file-set, semantic and byte digest validation remain mandatory. Reject dirty checkout, wrong origin/path, unexpected files, redirects and invalid manifest. Local configured repository and Node path must match. Plain exact pinned packages can be reviewed from an explicit directory without pretending Git provenance. No implicit fetch or remote access.
- External review seals the actual package, presentation, manifest digest and transport policy evidence. Acceptance rechecks the declared transport policy and reviewed consumer composition; original candidate directory is no longer needed. Existing exact Git accepted commit pin advances to the reviewed commit; branch/tag discovery ref stays unchanged. Git origin observation is not cryptographic publisher authentication. Explicit local checkout review is the supported external transport input; automatic discovery/fetch adapter remains to be integrated.
- Historical provider version reuse guard checks initial sealed bindings and committed review chain for the same Node/version with differing exact content; it is not a global version registry.
- Real diamond regression: a shared Parent arrives through two independently accepted branches; a single proposed update introducing inconsistent exact ancestor identities fails before any authority change, retaining the old deduplicated effective Rules. Compatible grouped review/acceptance is still needed for a coordinated transition that cannot be achieved by sequential valid partial updates.
- Resource registration uses the existing allocator and exact authority revision; preserve existing IDs, reuse the ID for every occurrence of a locator in the same Node, no unnecessary write when already registered. Resource move/reconcile with closure checks, multiple semantic owners, recovery, and legacy/onboarding integration remain open.

CLI examples (explicit isolated active workspace):

```sh
contextcanon typed --manifest loaded.json --scope example review-external nodes/child SOURCE-ID /path/to/verified/candidate --expected-sha256 SHA --expected-size BYTES
contextcanon typed --manifest loaded.json --scope example register-resources nodes/child --expected-sha256 SHA --expected-size BYTES
```

Accept the returned exact review reference using the existing `typed accept` command. No production migration, publication, propagation or merge. Next: reviewed coordinated acceptance for diamond updates and typed Resource move/reconcile using the existing closure/identity safeguards; complete legacy/onboarding seams, then I3.


## I2 coordinated acceptance and reviewed Resource relocation checkpoint

Exact code head `3929c4be08b8f93a50331e94e72f1bb384c598fa`, [CI 48425701519](https://github.com/SomeSunlight/context-canon/actions/runs/48425701519): both jobs green. 42 typed/graph/domain tests on Linux and Windows (two new coordinated acceptance tests and six new Resource tests), six generic Dependency Core and eight Snapshot Engine tests on both platforms, six capture tests, all five frozen corpus cases/25 Nodes, real isolated #158 adoption green. Superseded group-only CI 48424994682 was cancelled, not passing evidence. General tests workflow 48425701487 was still in progress at checkpoint; full exact-head final gate remains mandatory.

### Coordinated direct pin vector

- `typed_acceptance.py` accepts a deterministic v2 review vector of at least two distinct direct provider identities for **one** consumer. The existing v1 singleton receipt remains readable and uses the same preview, decision chain, historical provider version checks, pending marker, recovery/cancel and commit path. Packages, exact bindings and presentation evidence are sealed from one declared observation; candidate vector sorted by logical provider identity. Build only the complete prospective composition, not invalid intermediate pin states. Change the consumer authority once and bump its version once.
- Shared `DomainCommands.review_group` and CLI `typed review-group` take repeated authorized local provider paths and/or explicit external candidate inputs. The compatible local Diamond, input-order determinism, stale/duplicate rejection, same-file atomic transition, interruption/cancel/resume, mixed v1/v2 replay and actual CLI/API equivalence are verified. Mixed local/external vector inputs are supported by the same implementation; dedicated mixed-vector transport regression remains to be added.
- Real conflict test retains refusal of either singleton change while the other Parent still references the old shared ancestor. Both compatible Parent updates together succeed, preserve one deduplicated effective Rule and leave other Nodes' artifacts unchanged. No global propagation, multi-consumer atomic transaction, or implied artifact compliance.

```sh
contextcanon typed --manifest loaded.json --scope example review-group nodes/child --provider nodes/parent-a --provider nodes/parent-b --expected-sha256 SHA --expected-size BYTES
```

Accept the exact returned review using the existing `typed accept` command.

### Reviewed Resource relocation

- `compiler.py` reuses its existing file-overrides seam, now with explicit absent-file overrides and lazy byte access, so the real compiler sees old/new prospective files without creating or deleting either path. All existing frozen oracle comparisons remain unchanged.
- `typed_resources.py` requires the complete explicitly authorized disposable repository Node scope, an exact source byte revision, canonical same-file-type paths, same physical Context owner, absent destination and stable Resource IDs for every affected authored reference. Reject unregistered references, redirection, incomplete scope, collisions, closure changes and unrelated Node artifact changes. Reuse existing relative Markdown closure and inbound Markdown link checks. Rewrite all affected typed locators, not generated or legacy authority. Other Markdown inbound links are advisory as observed at review time, never rewritten.
- Seal all exact authority revisions, Resource bytes, before/after compiler fingerprints, proposed locators, identities, diffs and inbound-link report. Review is read-only with respect to project files. Apply checks exact evidence and current preconditions. A separate durable pending marker blocks build, authoring, acceptance and migration rollback while the Resource/file and multiple authority writes are in transition. Use non-clobbering hardlink staging, verify before/after bytes and actual final compilation; retain immutable attempt/outcome evidence. Recovery can resume or cancel; unknown bytes or changed reviewed observations fail closed. Cooperative filesystem boundary, not protection against hostile concurrent writers or whole-system power-loss guarantee. Hardlinks must be supported; no cross-volume fallback.
- Explicit reconciliation of an external rename is supported **when the exact move review was sealed before the rename**. It validates old absent/new exact and updates the locators. Cancelling such reconciliation preserves the externally renamed file and restores the prior unresolved locator state; cancelling a normal move restores original file/authority bytes. Historical baseline discovery for a rename already made without prior review and candidate search/status still require integration. Cross-Node physical rehome and automatic ordinary Markdown rewrite remain unsupported. Inbound links are not automatically repaired.
- Six focused tests use a real Git fixture with two semantic owners of one Resource, relative linked document, ordinary inbound README, and a third consumer with its retained accepted package. Verify deterministic review, both stable IDs, both locator changes, unchanged consumer package, reviewed external rename, closure/collision/stale/incomplete scope refusal, injected multi-owner partial write, pending guard/cancel/resume, refusal to overwrite unknown bytes. Windows and Linux green.

```sh
contextcanon typed --manifest loaded.json --scope example review-resource-move docs/old.md docs/new.md --expected-sha256 RESOURCE_SHA --expected-size RESOURCE_BYTES
contextcanon typed --manifest loaded.json --scope example apply-resource-move --review-sha256 REVIEW_SHA --review-size REVIEW_BYTES
contextcanon typed --manifest loaded.json --scope example apply-resource-move --review-sha256 REVIEW_SHA --review-size REVIEW_BYTES --reconcile
contextcanon typed --manifest loaded.json --scope example recover-resource-move
contextcanon typed --manifest loaded.json --scope example cancel-resource-move
```

Next: explicit typed Git discovery/fetch using existing transport, historical Resource status/reconciliation and remaining legacy/onboarding seams. Full fresh onboarding and productive publication/cutover remain I6 gates. I2 remains active. No live project mutation, publication, release or merge.


## I2 closure — discovery, historical Resource evidence and legacy lifecycle seam

Exact code head `777e30f0dcc23c4aac478b59e0dc29e30e46df25`, [CI 48436837905](https://github.com/SomeSunlight/context-canon/actions/runs/48436837905): both jobs green. 49 typed authority/workspace/graph/domain tests on Linux and Windows (seven additional tests), eight Snapshot Engine and six generic graph tests on both platforms, six capture tests, all five frozen real cases/25 Nodes, 211 immutable package locations, isolated #158 adoption. Earlier discovery/history head `685e8fba` passed CI 48436130620 with 48 tests. First lifecycle test at `868708f` failed on an incorrect temporary manifest directory name, not an authority/transport failure; corrected fixture and complete focused exact-head rerun green. General full tests workflow 48436838008 is a separate gate; do not infer success from the focused run.

- `typed_candidates.discover_external_candidate` reuses existing Git clone/discovery/ref and configured local mapping. Explicit review-only discovery uses temporary checkout, validates exact committed regular-file bytes against the authorized origin/Node path and complete package manifest, seals evidence before the temporary checkout is discarded. Legacy exact accepted SHA is not mistaken for the moving discovery branch; explicit ref supported. No write to legacy source or carrier, no implicit network access. The real local Git clone fixture proves default discovery, exact commit discovery, stable review and acceptance after upstream disappearance. Configured local discovery and mixed local/external coordinated vectors verified. CLI `typed review-discovered` announces transport discovery on stderr before starting; acceptance remains separate. Remote authentication/real hosted remote transport operational verification remains I6; existing transport logic retained.
- `typed_resource_history.py`: initial conversion captures a verified compiled package observation for every scoped Node; explicit `checkpoint-resources` refreshes the sealed historical evidence without publishing or changing accepted pins. Previous sealed records remain content-addressable; latest pointer is not a new authored authority. For a missing registered Resource, every semantic owner must agree on historical ID, original repository path, exact root bytes and package-relative Markdown dependency paths. Search only declared complete repository scope and Git-visible tracked/nonignored candidates; report unique/ambiguous/missing/unverified separately. Candidate discovery does not compile missing inputs, automatically choose a match or accept a change. Historical review v2 binds the exact sealed baseline, validates candidate bytes and closure and uses the same prospective compiler/transaction recovery as reviewed normal moves. Existing v1 reviews still readable. Generated package carriers need not exist. Ambiguous duplicates, changed content, changed closure, refreshed history and retained Resource IDs tested. This is an exact match to the last explicit checkpoint, not proof that an unobserved edit never occurred. Candidate search does not infer semantic renames with changed bytes. Directory-target histories without sufficient stored closure evidence and missing old parent directories remain conservative limitations; no silent guessing. Ordinary inbound Markdown links reported, not changed. Cooperative filesystem scope remains in force.
- Explicit `typed prepare --disposable`, `activate --disposable`, `rollback-activation --disposable` expose the I1 lifecycle through the same manifest route. Existing accepted legacy onboarding can hand its completed Node set to this isolated conversion seam. The legacy parser refuses active YAML or marked compatibility source except explicit read-only projection inspection; legacy CLI guards repository scope before build/author/resource/onboarding writes (generated/handoff surfaces excluded). A real CLI regression verifies prepare unchanged originals, explicit activation, rejection of legacy build/onboard init/Resource registration, exact YAML unchanged, rollback and exact legacy compile. No automatic live cutover. The guard is a cooperative application boundary, not protection against arbitrary filesystem writers or all private legacy helper calls. Full twelve-step fresh onboarding against final architecture and productive generated outputs/links/authority cutover remain the existing I6 integration gate, not claimed complete here.

```sh
contextcanon typed --manifest loaded.json --scope example review-discovered nodes/child SOURCE-ID --expected-sha256 SHA --expected-size BYTES
contextcanon typed --manifest loaded.json --scope example checkpoint-resources
contextcanon typed --manifest loaded.json --scope example resource-status
contextcanon typed --manifest loaded.json --scope example review-resource-move docs/old.md docs/new.md --historical --expected-sha256 RESOURCE_SHA --expected-size RESOURCE_BYTES
contextcanon typed --manifest loaded.json --scope example apply-resource-move --reconcile --review-sha256 REVIEW_SHA --review-size REVIEW_BYTES
```

**I2 exit:** shared Dependency Core, scoped headless queries/CLI, authoring, exact review/acceptance, coordinated conflicts, Resource history/relocation and explicit legacy lifecycle seam are verified in the isolated incremental track. No production publication, migration, consumer writes or merge. I3 may start on this API; additional production/integration checks remain in I6. I3 follows the accepted React/TypeScript/Vite/Ant Design and local FastAPI/OpenAPI trial, with explicit authorized manifest scope, loopback/auth/origin protection and safe rendering. First prove the shared read API over HTTP and actual Library/current/all scope, then real content/tree/detail/search/raw graph routes, editing/export, keyboard/accessibility and measured real-corpus performance. Do not substitute mock vision data for actual authority. Keep Issues/Decisions and reconciliation functionality in I4/I5 and expose unavailable coverage honestly until those engines exist.
