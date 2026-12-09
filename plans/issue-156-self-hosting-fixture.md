# Self-hosting first slice — #156

Research only. Owner completed Phase 1 on 2026-12-07; no architecture approval, production implementation, migration, package publication or merge.

## Exact inputs

- Accepted ContextCanon main `5224bc17636c59209a23d62147bd1197baf2a9fd`: four existing Nodes (Gateway, Framework Development, Foundation, Development Workflow). Existing library views reused at the same revisions, Framework source and official output retrieved; all four package manifests retrieved. Framework's two accepted Parent versions and normalized/package digests match the respective frozen manifests. Gateway has zero rules and no imports; its Topic points to Framework Development. This is navigation, not inheritance.
- Research branch input `2a5f849471bf56f4d38cc26f2a98ac5b50f8ea2f`: PLAN, STATE, architecture overview and target architecture. These are separate research evidence, not accepted package content. The previous preview remains available at the exact commit.
- Actual GitHub Issues #143, #144, #149, #151–156 retrieved on 2026-12-07; GitHub remains authority. The preview does not assert native sub-issue or blocking relationships; grouping and coordination are explicitly proposed. No agent tickets fabricated. Owner direction is a recorded summary, not an Issue state transition.

| Context | Local rules | Local Topics | Effective rules |
|---|---:|---:|---:|
| ContextCanon Gateway | 0 | 3 | 0 |
| ContextCanon Framework Development | 13 | 9 | 43 |
| ContextCanon Foundation | 13 | 3 | 13 |
| Development Workflow | 17 | 4 | 17 |

Resource target locators and manifest hashes are retained; resource bodies are linked to exact accepted repository paths, not all embedded or independently byte-verified. Exact old CONTEXT.md exports are available from the existing library and new Framework entry; new engine not implemented. Existing Dispatcher fixture is preserved. The preview is not a converter and cannot demonstrate semantic parity.

## Context boundaries to review

GUI is the only authored new candidate; proposed Framework parent is not active. Application API/CLI/MCP, compiler/graph, Workspace, process guidance, Sources/Interpretations and Work/Change/Learning are provisional design areas (not six invented normative Nodes). Split only where independent governing knowledge, lifecycle, authority or reuse justifies it. Reuse existing Framework Topics for compiler/composition and Development Workflow for work guidance. Grouping and Issue dependency are distinct from normative inheritance. The current slice links actual Issue bodies and PLAN/STATE evidence; full scoped history, decision application and portable self-hosting handoff remain to explore.

## Real-project corpus inventory (initial, not conversion coverage)

| Repository | Exact main revision observed | Authored source paths |
|---|---|---:|
| Llama_Dispatcher | `6180c6a72427eb2f3c23c59c1f0a801892bf9a42` | 3 |
| ai-workstation | `f5cf787482002dfa0e8361b94f3374021d686464` | 9 |
| ai-workstation-linux | `3ae70cb26fed95f8899da8f0c55ae6e1703920a4` | 1 |
| ContextCanon | `5224bc17636c59209a23d62147bd1197baf2a9fd` | 6 |

Complete trees returned without truncation; counts are source-path inventory only for the other projects. No claim yet about actual overrides/removes or historical versions in these additional repositories. Dispatcher preview retains its earlier frozen revision. Next qualify exact manifests, authored sources and resources for each project; identify Hello World Extended and additional owner repositories, then freeze the corpus and semantic comparison contract. No live edits or migration.

## Verification and known blockers at the starting head

- [Dedicated Vision Preview browser smoke](https://github.com/SomeSunlight/context-canon/actions/runs/47873016328): success.
- [Technology trial](https://github.com/SomeSunlight/context-canon/actions/runs/47873016324): failure; ambiguous Add rule locator (Linux/Windows).
- [Repository tests](https://github.com/SomeSunlight/context-canon/actions/runs/47873016335): generated drift failure; unpublished GUI candidate discovered by existing build/check, plus root drift. Windows portability passed. Do not publish/build the candidate merely to make CI green. Resolve trial fixture isolation separately before architecture approval.
- Integration commit `c74db84849b896db62b3fc9a15ebd28fb5bf3e84`: JS syntax and DOM-stub smoke passed; 884 objects, 503 edges, no missing endpoints; Framework and Issue #156 detail render, two accepted Framework Parents. New head verification must be read from live CI; no claim of green before it completes.

## Final owner review (2026-12-09)

First slice accepted as sufficient, no additional mock history/dependency/handoff work requested. Full functionality belongs in the product, including cross-Context find, scoped decision/issue views and portable continuation. The real project corpus is accepted in principle; qualification is an early engineering coverage exercise, not another preview gate. #157/#158 provides the first real shared-rule/adoption/artifact-reconciliation example for GUI and CLI regression. Keep the candidate unpublished and separate from live rollout. See [consolidated architecture](issue-144-architecture.md).
