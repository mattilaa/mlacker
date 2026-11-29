# Release mlacker

The [Release workflow](.github/workflows/release.yml) publishes a minor release
from a named branch after the existing version checks and macOS build and
tests pass on the selected commit. Pushing the release branch alone runs
ordinary CI. Dispatch Release when you want to publish.

## Prepare

1. Choose the current committed source you want to ship. Find the previous
   published stable release and review the Git log and diff from its tag to
   the selected source commit.
2. Create a branch named `release/vX.Y.0` from the selected commit, where
   `X.Y.0` is the next minor version. For example, `0.3.3` becomes `0.4.0`.
3. Run `python3 scripts/bump_release_version.py --prepare-minor vX.Y.0`.
   Write the user-visible changes since the previous release as Markdown
   bullets in `release-notes/vX.Y.0.md`.
4. Commit `version.txt`, `mlang.toml`, and the notes, then push the release
   branch. See the [preparation skill](.github/skills/mlacker-version-tag/SKILL.md)
   for the release range and commit message.

## Test and publish

Once the release tooling is on the default branch, select the candidate
branch in **Actions → Release → Run workflow**. Set `candidate_sha` to the
full branch tip SHA and leave the draft inputs at their defaults.

```sh
gh workflow run release.yml --ref release/vX.Y.0 -f candidate_sha=SHA
```

The workflow tests the dispatch commit, builds the installer on that same
commit, and checks that the branch still points to it before tagging and
publishing. A failed test blocks publication. Verify the run, tag, bulleted
notes, and installer, then merge the release branch back into the development
branch so the next minor bump starts from the released version. See the
[verification](.github/skills/mlacker-release-check/SKILL.md) and
[publishing](.github/skills/mlacker-publish-release/SKILL.md) skills.
