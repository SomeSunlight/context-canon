# ContextCanon — working glossary

Working language for #144; revise through UX trial and architecture approval. This is not a final schema or new normative rule set.

| Term | Meaning |
| --- | --- |
| Workspace | The working scope in which known/local and authorized discoverable external objects can be navigated; not a Node, directory or global registry. |
| Node | Stable human-owned context scope, usually rooted in a repository directory; carries local content and typed relations. |
| Perspective | Projection of the same domain graph emphasizing Parents, Dependencies or Changes; independent of Workspace and selection. |
| Occurrence | One appearance of an object or relationship in a projection, with path/revision context; not another identity. |
| Selection | One or more objects currently read/edited; does not redefine the Workspace. |
| Parent / Child | Normative provider / direct consuming Node relationship. Several Parents possible; no precedence by order. |
| Reference | Informational relationship; not normative inheritance. |
| Import | A declared Parent or Reference from a consumer towards a provider. |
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
| Dependency | Explicit typed relationship (e.g. consumes, implements, verifies) between objects/artifacts; not necessarily Parent. |
| Observed change | Deterministic difference against a known baseline, not a semantic conclusion. |
| Intent | Authored future development objective at its origin. |
| Finding | Potential impact or obligation needing assessment; not proof of a defect. |
| Action | Scoped proposed/authorized work, possibly addressing multiple findings. |
| Work package | Candidate grouping of related actions/findings/intent concretizations; not a new mandatory process. |
| Evidence | Revision-bound support for an assessment or verification; stale evidence is historical. |
| State | Derived facts about availability, acceptance, applicability, implementation or verification; do not collapse into one compliance flag. |
| MVR | Minimum Viable Replacement preserving existing product behavior and onboarding, not the whole future roadmap. |

Class vs element kind, exact Kp/Kc nomenclature, contract semantics and change grouping remain open. Keep glossary in the final architecture, not just UX prose.
