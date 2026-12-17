# Discovery and accepted packages

A typed Node can own a `discovery` list in `CONTEXT.node.yaml`. Each entry
names an existing pinned direct import. Its repository kind, location,
repository-relative Node path and optional Git discovery ref locate future
candidates. Editing these fields does not change the accepted package or
trigger propagation. Ordinary offline compilation reads the accepted package.

For a pre-existing typed Node, use `typed --manifest FILE --scope SCOPE
import-discovery NODE --expected-sha256 SHA --expected-size SIZE`.
The preview reads the old config locally and shows the exact locations that
would become project-authored data. Check personal filesystem paths before
retaining or sharing them. Apply with `--apply-revision REVISION`. Stale
Node or discovery revisions refuse. A mismatch between inline Git and central
repository/path or a conflicting moving ref requires an explicit location
choice. An accepted commit SHA and a discovery branch serve different purposes.

With the list present, candidate discovery uses only the typed entries.
An empty list selects explicit package input only, subject to provenance
requirements. An older Node without the field uses its existing compatibility
route. Direct YAML edits and the shared API use the same validator. A change
of route requires a fresh candidate review. Only separate reviewed acceptance
changes pins and records the provenance of the selected candidate.
