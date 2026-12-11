# I0 — immutable regression corpus and legacy oracle

Status: real corpus qualification passed on integration commit `3fda01a51ed2a840c736bf40bff7b5b85233e208` ([run 48348783962](https://github.com/SomeSunlight/context-canon/actions/runs/48348783962)). The subsequent assertions pin those observed report digests and expected output drift. The accepted legacy implementation is independent of the candidate: install exact main commit `0eaaa94366105c2612a75a3036026abdc9945d25`, not the integration branch.

## Corpus

The machine-readable [registry](../scripts/mvr_corpus_cases.json) is the durable inventory of exact Git commits, trees, manifest SHA-256, and qualified legacy reports. The four accepted public projects have 19 discovered live Nodes, 169 verified retained/current packages, 106 local Rules, 25 Topics and 17 direct normative Parent imports. Historical packages cover v0, v1, v3 and v4. This counts package locations, not unique identities. All four produced zero published-output drift. Library and Hello World Extended are included in the ContextCanon snapshot, not semantically re-onboarded. The separate #157/#158 candidate contains six Nodes and 42 verified packages; its changed authored workflow adds one Rule and one Topic, and has five expected generated-output differences confined to Development Workflow. It is neither accepted nor propagated.

## Reproduce

From an integration checkout, with a fresh destination outside the source repository:

```sh
python -m scripts.mvr_corpus_ci /absolute/new/corpus --capture-only
# Install the independently pinned legacy implementation into a separate environment.
python -m scripts.mvr_corpus_ci /absolute/new/corpus
```

See the [isolated CI recipe](../.github/workflows/issue-144-mvr-corpus.yml) for exact installation and execution. Alternatively acquire from an authorized local clone using `python -m scripts.mvr_corpus freeze LOCAL_CLONE DEST EXACT_COMMIT` and verify using `python -m scripts.mvr_corpus verify DEST EXACT_COMMIT`. The latter commands need no network. Retain the resulting verified bare repository and manifest locally for offline replay. Do not put private projects into public CI, upload raw reports or snapshots, or execute scripts from captured projects. CI workspaces are disposable; the repository retains pins and expected digests, not duplicate copies of every blob. A remote commit must still be obtainable for a fresh acquisition; existing frozen local copies do not depend on it.

Capture transfers exact Git objects, verifies the graph and canonical tree inventory, refuses existing destinations and external object-store dependence, and never copies uncommitted working-tree files. The shallow history boundary is intentional for this fixture: all committed package history in the pinned tree is retained, not the entire upstream Git DAG. Real-project source, accepted package and resource bytes remain distinct. Real cases have regular tracked blobs only; raw compiler checkout refuses symlinks, gitlinks and unresolved LFS pointers. The first run correctly rejected CRLF conversion in AI Workstation; a clone-local attributes override now preserves raw bytes without changing project source or weakening checks.

## Versioned comparison contract

`contextcanon/mvr-git-corpus/v1` records ordered Git path, mode, kind and object ID under exact commit/tree/object format. `contextcanon/mvr-legacy-oracle/v1` records authored semantic structures (minus absolute checkout paths), effective package structures and identities, export digest, expected output byte SHA-256 by relative path, exact published manifest byte SHA-256, independently verified historical packages and explicit drift. Two fresh Compiler instances must produce identical canonical reports; checkout tracked bytes and status must remain unchanged. The baseline's existing loader, parser, compiler and output algorithms are reused, not imitated from screenshots. Canonical report SHA-256 is pinned for each case. Comparison during I1 must report object-level semantic differences, missing/extra identities, bindings and output bytes; never replace the legacy oracle with the new engine or waive differences just to obtain green CI. Legacy source compatibility formatting may be classified separately only where architecture permits it. Exact historic published bytes and accepted pins are mandatory.

## Coverage and gaps

The existing production suite passed Linux and Windows portability in [run 48347943511](https://github.com/SomeSunlight/context-canon/actions/runs/48347943511) (514 tests on Linux, including five initial capture tests; generated output check green). The CRLF regression was added afterward and all six capture tests passed in the qualified corpus run. This is baseline characterization, not proof of new-engine behavior.

| Behavior | Existing evidence / preserved regression |
| --- | --- |
| Real authoring, IDs, pins, effective output, Resource closure and exact historical package bytes | All four accepted corpus cases, existing compiler and package loader |
| Shared rule change without publication | Frozen #158 candidate, expected drift only; actual I4 adoption/verification/headless workflow remains pending |
| Reference vs normative Parent, non-transitive Reference and exact identity | No local Reference in these four accepted snapshots; retain `test_parent_reference`, `test_onboarding_relationships`, `test_candidate_lifecycle` |
| Overrides, removes, diamond conflict | No local changes in accepted snapshots; retain `test_diff` and `test_walking_skeleton`, including conflict without source precedence |
| Resource identities, moves, ambiguity, binary and authenticated closure | `test_resources`, `test_resource_notes`, `test_version_store`, `test_propagation_review_ux` |
| Offline exact pins, unavailable or corrupt history, update acceptance and rejection | `test_external_sources`, `test_local_unpinned_propagation`, `test_version_store`, real Issue #139 reproduction |
| Twelve-step onboarding, portable handoffs and recovery | Frozen Hello World Extended; existing `test_onboarding_*` suite, including shared fixture inventory, twelve-step walkthrough, placement/acceptance, relationship decisions, reset, migration and interrupted transaction recovery |
| Private GitHub Local productive use | Not captured here; authorized local-only regression and pilot deferred, no private data acquired |
| Fresh new-authority onboarding, converter parity, independent edit/rebuild, new rollback, Windows new capture | Not yet proved; I1/I2/I6 acceptance gates, not I0 evidence |

Do not synthesize alternative real-project knowledge to fill a coverage gap: reuse the existing focused fixtures and tests first. The I0 baseline is the comparator, not an implementation of Snapshot Engine, Dependency Core or new authoring authority.
