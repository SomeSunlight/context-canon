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
| Handoff owner, manifest and unique returned RESULT.json | Git-visible at the task control path, including before validation. Review private content before committing. |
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

## Closing a published run

From the project checkout, select the exact frozen snapshot. Use the same
`--workspace` for custom in-repository workspaces. Older proposals that
reuse catalog packages may need `--catalog-package PATH` pointing to a
retained copy of that exact version. A different provider version cannot
satisfy its binding. Existing human PLAN files need no upgrade.

```sh
contextcanon onboard close SNAPSHOT --step 13
contextcanon onboard close SNAPSHOT --step 13 --apply --expected REVISION_13
contextcanon onboard close SNAPSHOT --step 14
contextcanon onboard close SNAPSHOT --step 14 --apply --expected REVISION_14
contextcanon check --all .
```

STEP 13 compares the retained proposals with the frozen Evidence and completed
placement review. It reconstructs the selected handoff inputs and archive
and checks every returned result against the exact validated proposal.
It preserves both proposal byte streams in the run before retiring the copies.
Changed inputs, unique unimported results and additional files require attention.
Missing historical Evidence requires an exact original or backup.

STEP 14 shows the exact files to retire, current Node identities, accepted
outstanding findings, evidence references and Git status. Review local changes
and commit any history you want to keep. Apply first writes the receipt under
`.context/closed/`, then moves the two reviewed directories into its holding
area. It recompiles and checks the published Nodes while both original paths
are absent. User-maintained canonical sources can have evolved since publication.
The current package digests must agree before and after detachment.
A failed independence check restores both complete preimages. Once verified,
the command removes only the reviewed bytes. Resume interruption with the
same command and revision. A completed receipt is independently readable.

The inventory baseline and scope routing remain useful for subsequent inventory
work and neighboring runs. The selected inventory acceptance and matching
completed migration receipt can retire. Shared immutable packages remain.
STEP 14 is the end of run-local reset history. A user commit made before closure
can restore that earlier state. Neither closure step changes Git history.

## Recovering a single damaged retained artifact

Issue #133 was already repaired in main by #132. At the affected version, the
stored file had a second terminal newline. The available Git history identifies
the byte difference, without establishing what wrote it. The immutable package
manifest and the exact donor remained intact. For a disposable copy or a
separately authorized recovery, select the retained version directory, the
artifact's manifest-relative path and an independently available donor file.

```sh
contextcanon versions recover-file VERSION_DIRECTORY ARTIFACT --donor DONOR
contextcanon versions recover-file VERSION_DIRECTORY ARTIFACT --donor DONOR --apply --expected REVISION
```

Preview verifies the entire proposed package in memory, including the manifest,
file set, each length and SHA-256, both package digests and the version-library
locator. Apply replaces the reviewed preimage of that one file. The donor name
has no authority. Ordinary build/check still refuse corrupt packages.

For a same-identity rebuild, retain authored Nodes, their Resources, the exact
accepted packages and the durable checkpoint. Restore into a fresh external
runtime and compile offline. Rollback of a pristine typed activation restores
the exact pre-conversion authoring. An independent copy that needs new Node
identities requires its own reviewed remapping scope under #106.

The managed Git attributes cover manifest-bound package directories and
typed authoring/legacy projection files. Give project-owned authored Resources
that require exact bytes their own Git attributes before the first commit.

After STEP 13, explicit reset supersedes the matching provisional closure receipt. The receipt remains under the project-owned closed records. Interrupted closure must complete first. A later closure requires a fresh preview.

A clone can retain the exact raw returned result and manifest without any task input copies. Opening that handoff reconstructs missing input copies from its committed exact manifest and frozen Evidence. Existing altered inputs still refuse. Neither Git restoration nor input regeneration imports or accepts a result.

Reusing the same Evidence location for a later run requires a fresh STEP 14 preview. Each completion retains its own receipt. Retrying the preceding completion with its exact revision leaves the new live run intact.
