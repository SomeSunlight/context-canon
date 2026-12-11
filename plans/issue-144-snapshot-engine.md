# I1 — Snapshot Engine first vertical proof

The I0 gate is complete. The first I1 production seam is implemented in [snapshot_engine.py](../src/contextcanon/snapshot_engine.py) and [snapshot_packages.py](../src/contextcanon/snapshot_packages.py). It is not yet wired into live CLI, authoring or acceptance.

## Contract and implementation decisions

- Explicit authorized local store; no discovery, network fetch, publication, acceptance, garbage collection or project mutation. Physical locator is not identity.
- Immutable full SHA-256 plus byte length; deduplicated byte objects under a shallow two-character shard. Canonical, versioned, typed relative-path manifest `contextcanon/snapshot/v1`; manifest itself is sealed as a byte object. File order does not affect identity; exact spelling and file content do. Restore verifies every requested object and returns bytes without writing to the working tree.
- Fully written and verified same-directory staging file, then atomic non-replacing hard-link publication. Equal concurrent publication is permitted, wrong or corrupt material fails closed; no overwrite/repair guess. Unsupported filesystems fail closed. Reparse points and symlinks in the store are rejected. The selected root and its parent are trusted authorized local filesystem scope; this is not protection against hostile concurrent filesystem manipulation. Whole-system power-loss durability and production storage path selection remain open. No removal of unreferenced material.
- Generic engine does not know about Context semantics. Context adapter uses the existing exact package validator and separately supplied Node ID, version, normalized digest and package digest, refusing a wrong binding even when byte objects exist. Storing a candidate does not accept it.
- The API is a first implementation seam, not final project Hdez schema or global layout. No permanent duplicate authoring, accepted package publication or live migration. Existing compiler and workflows remain unchanged.

## Verification

At code head `51b92cc31308bd0fe7ab53aa8c930ce5ae8ebf5a`, [CI 48350003616](https://github.com/SomeSunlight/context-canon/actions/runs/48350003616) passed both jobs: eight focused Snapshot Engine tests on Linux and Windows; six I0 capture tests on Linux; all five frozen legacy oracle reports; candidate package snapshot roundtrip. The candidate process uses `PYTHONPATH=src` only after the independently installed legacy oracle generated and verified its reports.

| Case | Exact package locations sealed and resolved |
| --- | ---: |
| ContextCanon and Library | 42 |
| Llama Dispatcher | 22 |
| AI Workstation | 101 |
| AI Workstation Linux | 4 |
| Unaccepted #158 candidate | 42 |
| **Total** | **211** |

456 distinct immutable objects were retained in the disposable proof store. Every package was sealed in two input orders, resolved via a fresh local store instance, and compared with exact original files, complete legacy package semantics and export digest. Every deliberately wrong Node binding was rejected. This is historical package-byte and binding parity, not full authoring/converter parity or productive acceptance. The private pilot is not included. Existing fixture copies, project sources, and main are unchanged.

## Next I1 work

1. Define versioned typed human-owned Node authoring representation and strict validation (use existing parser/model semantics, preserve legacy unknown/unrepresented bytes explicitly, no semantic re-onboarding).
2. Implement deterministic converter and an opt-in compiler input seam; preserve exact accepted bindings, source and effective output semantics. Use one authoring authority within the disposable converted copy; compatibility Markdown is projection only.
3. Demonstrate direct typed edit and rebuild without reading legacy source, complete real corpus comparison, Resource handling and explicit loss/ambiguity reporting, failure recovery and scoped rollback.
4. Record exact-head evidence before completing I1; no promotion to I2 until this gate passes. Do not remove or weaken legacy tests.

## I1 completed — durable authority and exact reproduction

Code head `76a5a87cf6994b748b735661a4642e3dab81015c`, [CI 48372156896](https://github.com/SomeSunlight/context-canon/actions/runs/48372156896): both jobs green. 6 capture, 8 storage, 13 typed-authority/workspace tests (storage and typed tests also on Windows); all 211 package locations and 456 deduplicated package-byte objects; all 25 Nodes in the five exact cases independently compared, with zero differences from the frozen oracle (the five expected #158 publication differences remain unchanged).

- `typed_nodes.py` owns strict human-editable YAML; legacy conversion preserves IDs and exact accepted bindings, reports presentation-only loss, and seals the original bytes. `typed_projection.py` renders a marked read-only legacy source view. It refuses representations the legacy grammar cannot express. Direct invalid YAML never falls back.
- `typed_workspace.py` introduces a deliberately opt-in disposable workspace boundary. Explicit authorized Node paths, external local control/store, canonical sealed conversion receipt with original, initial YAML, generated projection and consumer-scoped package/presentation revisions. Prepare does not modify Node files. Activate verifies complete inputs, stages per-file atomic writes and commits the mode marker last. Reopen from disk only; interrupted activation/rollback explicitly resumes after verifying known bytes. Rollback refuses unknown or edited files and retains evidence. Ordinary edits require exact previous byte revision, unchanged Node identity and dependency acceptance, valid full composition, sealed before/after revisions and a durable attempt receipt; actual current bytes determine whether the write took effect. Direct structured-file edits use the same fresh validation on build.
- `snapshot_packages.py` resolves every exact accepted local import from the sealed consumer binding even with the provider not loaded. A discovered legacy distinction: package manifests sort Topic targets for canonical serialization, but live local compilation preserves authored target order. Initial always-sealed run 48371603725 correctly failed byte parity. A separate verified immutable presentation permutation preserves the observed order per accepted binding without altering historical package bytes, semantic data, digests or oracle. Only exact complete permutations are allowed. Windows short/long temp-path alias fixture corrections were also verified. Reference material remains local and non-normative; override/remove, stale revisions, corrupt/missing/wrong-scope material and interruption regressions pass.

Limitations and follow-up gates: the workspace is not a general transactional filesystem or a production migration command. A cooperative lock and preconditions do not prevent an external editor racing a write; interrupted locks require explicit inspection. Whole-system power-loss durability is not asserted. Legacy carrier directories still provide byte-identical historical link locations, and exact legacy output still includes the old authoring link; the marked projection directs to YAML. Productive paths, authority-aware user-facing output, acceptance operations, resource moves and onboarding/activation integration are I2/I6 work. Old runtime remains a temporary regression oracle; no live sources, consumers, publication or main modified. I1 vertical proof is complete; I2 proceeds.
