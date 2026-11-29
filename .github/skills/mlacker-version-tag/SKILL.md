---
name: mlacker-version-tag
description: Prepare mlacker's next minor version and write bulleted notes from changes since the previous published release.
---

# Prepare a minor release

Follow [the release process](../../../RELEASE_PROCESS.md). Record the chosen
source commit and fetch its tags. Unless the maintainer specifies another
commit, use the current committed checkout. Preserve uncommitted work by using
a separate worktree if necessary.

Identify the latest published stable GitHub Release and verify its tag is an
ancestor of the source commit. If it is outside that history, resolve the base
before preparing notes. Review `git log PREVIOUS_TAG..SOURCE_SHA` and
`git diff PREVIOUS_TAG..SOURCE_SHA`. Write one `- ` bullet per user-visible
change in `release-notes/vX.Y.0.md`. Combine related commits and omit release
bookkeeping.

Bump `X.Y.Z` to `X.(Y+1).0`. Reuse an existing candidate branch for the same
release. On `release/vX.Y.0`, run
`python3 scripts/bump_release_version.py --prepare-minor vX.Y.0` and commit
the two version files and notes using [the commit skill](../mlacker-commit/SKILL.md).
Push the candidate branch when authorized. The Release workflow creates the
annotated tag after tests and packaging pass.
