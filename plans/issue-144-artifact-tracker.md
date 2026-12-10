# I4 — Change Management and Artifact Tracker

Authority: #144, accepted architecture §5A, #157/#158. Work in isolated typed workspaces only. No consumer rollout, automatic adoption, automatic external Issue creation or writes.

## First vertical slice

An opt-in track has a stable ID, owning declared Node, explicit relation, source (exact repository file or effective Rule origin and ID), and existing dependent repository file. File locations are explicit, no directory scan or inferred semantic ownership; reserved generated/control paths and redirects are refused. This bounded slice does not yet model arbitrary section anchors, cross-repository artifact endpoints, variants or rename commands. Keep these as explicit follow-ups rather than infer equivalence.

A review binds source and dependent exact byte references separately. A current vector can be absent/unknown, not assessed, review required, or have an exact explicit assessment. Only compliant/inapplicable assessments establish a confirmed vector; needs-change preserves any previous confirmed vector. Neither source adoption nor dependent modification proves compliance. A deterministic finding ID identifies each track/revision vector; repeated observation/refresh does not create duplicates. Explicit assessment binds exact current vector, actor, rationale, and evidence path/hash, retains bytes through the Snapshot Engine, and appends an immutable review chain. Same assessment retries are no-ops. These are recorded human/agent claims, not automatic semantic verification.

Operational state is separate from normative YAML and compiled package. The single canonical artifact ledger lives in the authorized external workspace control and is included in the explicit Git-portable checkpoint, with schema-specific retained-object closure. Project-owned authorization is explicit on CLI writes. No automatic Git operations or arbitrary cache export. Current project files remain ordinary authored files. This still uses the isolated checkpoint model; production persistence/invalidation and private evidence authorization remain I6 gates.

## Verification

Synthetic independent source/dependent revisions, stale finding/ledger/evidence, missing endpoint, explicit dispositions, idempotence and restore. Real #158: register actual frozen Git transport implementation against consumer's effective CCW-018; before adoption Rule absent, after adoption dependent bytes unchanged and assessment unknown; explicitly retain bounded audit evidence on quiet blocking Git clone without claiming end-to-end runtime compliance. Preserve frozen original artifacts. Next: project-owned import findings, independent processing scope, group local actions, shared GUI/API/CLI/Markdown; real cross-project artifact audit and verification before I4 exit.
