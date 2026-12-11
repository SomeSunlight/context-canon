# Active onboarding: Git persistence (MVR candidate)

ContextCanon owns its managed process files; you own Git. The new policy does
not move the project or onboarding directories, stage anything, normalize an
existing index, or create missing historical records.

## Existing projects

From the selected project or subtree, preview:

```sh
contextcanon onboard git-policy .
```

For a custom workspace, add `--workspace PATH`. Review the proposed policy
files and the reported revision. Apply the exact preview using
`--apply --expected REVISION`. If the policy changed, preview again. Ordinary
`onboard init`, `prepare` and `structure-instruction` install the corresponding
policy at their explicit entry points. There is no Git operation on a mere PLAN
render. The two or three policy files are independently replaced; an
interruption is not a distributed transaction. Inspect a fresh preview and
retry.

The selected root and subtree managed ignore blocks retain the normal user
rules outside their markers. The root managed attributes preserve raw bytes
of the designated Evidence, review, immutable package and workspace paths.
Custom in-repository workspace paths are registered explicitly.

## What belongs in a commit?

| Material | Policy |
| --- | --- |
| Authored Context, selected Resources, exact accepted packages | Durable, retain |
| Active onboarding Evidence, human review, decisions, PLAN, recovery and migration records | Durable while required |
| Prepared task copies and ZIPs, unaccepted candidate scratch | Ignored; reconstructible inputs |
| Unique returned RESULT.json | Import and validate; preserve before deleting scratch |
| Personal IDE settings or credentials | Not project knowledge; review carefully, keep private |

A Git-visible file is not necessarily staged, tracked, committed or safe to
publish. Review actual Git status, user ignore rules and nested attributes
before committing. User rules may still override this policy; an external
custom workspace is not covered by the selected repository. Verify the
actual stored bytes of hash-bound data before relying on an archive or clone.
Never silently replace a missing historical file with a current one.

Frozen Evidence and accepted package identities are raw byte identities.
Git line-ending conversion, filters or working-tree encodings must not alter
their stored bytes. The tool does not run `git add --renormalize`, force-add
private data, or change previously accepted package manifests. If the old
working tree contains ignored state absent from a clone, use an independently
verified copy or backup; changing ignore rules cannot recover that state.

The staged rollout of Steps 13/14 (provisional and full closure) is separate.
Closure is not reset: do not use onboarding reset to delete a successfully
published run whose canonical Context must remain.
