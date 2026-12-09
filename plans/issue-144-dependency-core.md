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
