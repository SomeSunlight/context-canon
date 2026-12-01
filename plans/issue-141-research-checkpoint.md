# Issue #141 — historical research checkpoint

Archived from the November 23 research branch before merging its evidence. The following entries are historical, not the active project plan or a production storage decision. The newer #144 architecture discussion supersedes the proposed implementation sequence where incompatible. See [ADR and measurements](issue-141-storage-architecture.md) and [PR #142](https://github.com/SomeSunlight/context-canon/pull/142). Research scripts and workflow remain isolated; no runtime change or project migration.

### Original PLAN.md checkpoint (historical)

#### Issue #141 — physical history storage architecture, controlled research (2026-11-23)

**Current checkpoint:** Owner has squash-merged PR #140 into main (current accepted main `5e872f417a3a390dbd0b701506150dd8bcbef6c8`; correctness is outside #141). Work continues ONLY on research branch `research/141-history-storage-prototype`, without production storage modifications. [Decision/evidence](issue-141-storage-architecture.md).

- [x] Reconcile latest #141/#135/#121/#139, accepted main, PR #140, existing byte identity and ownership boundaries.
- [x] Independently cross-check the real #137 exact Git-tree baseline: 54 added historical files, 543,280 B summed path bytes, 12 new distinct Git historical blobs totaling 172,611 B; 55 history changes of 82 total, 8,677 of 9,198 added lines.
- [x] Compare explicit exact-byte CAS references, canonical tar and deterministic tar.gz against v4 using isolated four-Node and eight-edge **synthetic** Git repositories; include pack bytes, file counts, diff lines and byte-for-byte restore. The synthetic eight-edge case does NOT claim to replay the real #121 128-file operation.
- [x] Record data authority/lifetime and future read-only originals versus versioned interpretations and accepted Context; track the latter as future research [#143](https://github.com/SomeSunlight/context-canon/issues/143) without designing a chat importer.
- [x] State #135 search safety limits: even Git-tracked CAS object files can still be damaged by IDE-wide replacements; detecting digest mismatch is not prevention.
- [x] **Real same-workload #137 replay** (exact two Git commit trees) in temporary Git repos, all four formats on native Windows and Linux: [Actions #45270823570](https://github.com/SomeSunlight/context-canon/actions/runs/45270823570), code head `735fc37421d02404b4ff7b2dac2dda879a04811a`, both successful. v4 82 changed Git paths/+9,198 lines versus SHA-256 objects+refs 44/+3,814; archives 32/+529 text lines but 4 binary opaque archive paths. CAS checkout 9,183,552 -> 5,987,138 B; packed incremental Git size ~+20.7 KB v4 versus +23.7 KB CAS. Full matrix in [the ADR](issue-141-storage-architecture.md).
- [ ] Acquire actual #121 before/after revisions or explicitly define an approved full-scale equivalent; do not confuse a synthetic fixture with the owner-observed eight-edge/128-path result.
- [x] Prototype: retain existing v3 packages unchanged; hash-verify original v4 bytes, Node/version key, missing/corrupt CAS objects, exact 30-v4-package reconstruction after local offline Git clone on Linux and native Windows (CAS clone `core.autocrlf=true`); deterministic LF reference manifest bytes and Git `-text` object/reference rules.
- [ ] Production: complete mixed-v4/new runtime loader, full ContextCanon semantic validator and exported immutable v4 inspection, legacy/partly-onboarded and nested projects, branch/merge/recovery/interrupts, Windows long-path cases, migration/refusal/rollback; do not touch accepted v4 history yet.
- [ ] Owner reviews architecture before ANY production storage-format implementation PR, project migration, history retirement or merge.

**Stop boundary:** Research only. No runtime rewrite; do not merge this branch automatically. #121 retains per-Child approval/governance, #135 owns IDE protection, #117 onboarding guarantees are unchanged.



### Original STATE.md checkpoint (historical)

#### Physical history storage research #141 — accepted main and unresolved compatibility gate (2026-11-23)

**Accepted main:** `5e872f417a3a390dbd0b701506150dd8bcbef6c8` includes the owner's squash merge of [PR #140](https://github.com/SomeSunlight/context-canon/pull/140) at 2026-11-23 21:02:52 UTC. The previous Priority-A handoff block below is now a historical pre-merge checkpoint, not current status. Issue #139 is closed; #141 is the physical storage research, #135 wider IDE isolation and #121 semantic governance.

**Research branch, not ready for production:** [Draft PR #142](https://github.com/SomeSunlight/context-canon/pull/142), [ADR and exact matrix](issue-141-storage-architecture.md). The real #137 self-hosted optional-Resource addition is reproduced from the *same exact two committed Git trees* under all four candidate storage representations, in throwaway Git repositories; all [Linux and native Windows jobs at prototype code head `735fc37421d02404b4ff7b2dac2dda879a04811a`](https://github.com/SomeSunlight/context-canon/actions/runs/45270823570) pass. Real v4 change = **82 tracked paths / +9,198/-101 lines**; fully transformed exact-byte CAS simulation = **44 / +3,814/-101**; tar/tar.gz = **32 / +529/-101** plus four *binary* opaque archive diffs. CAS checkout shrinks from 9,183,552 B to 5,987,138 B; incremental packed Git growth is ~20.7 KB v4 versus ~23.7 KB CAS, not a storage-pack saving. This is a **counterfactual after full historical conversion**, not a safe migration implemented in ContextCanon.

**Prototype checks:** 30 retained historical v4 versions restored with exact member bytes and complete package digest; six existing legacy v3 versions remain untouched; full Node/version key checked; CAS missing/corrupt object rejected; identical full reconstructed v4 packages recover from isolated **offline Git clones on native Windows and Linux** with CAS clone `core.autocrlf=true`. Canonical refs use UTF-8 LF bytes and Git -text prevents historical object/ref EOL conversion. The independent synthetic eight-edge case is **not** an actual replay of #121's owner-observed 128 files; no approval behavior is changed.

**Open architecture gate:** full runtime mixed-v4/new loader and semantic validator, safe complete historical inspection/export, genuine #121 exact before/after fixture, branch switch/merge, interrupted-install recovery, partly onboarded/nested repositories, Windows path budget, user-facing IDE Find/Replace prevention (#135), one-time conversion overhead and owner permission for migration are all unproven. Future confidential read-only originals and independent interpretations are tracked in [#143](https://github.com/SomeSunlight/context-canon/issues/143); they must not be silently Git-committed. The active code and accepted historical packages remain unchanged; **no merge or production storage PR authorized**.

