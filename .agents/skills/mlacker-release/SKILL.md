---
name: mlacker-release
description: Assemble selected mlacker changes on a release branch, verify CI before promoting them to main, then bump the version and publish a tested GitHub release with bulleted notes.
---

# Release mlacker

1. Fetch `origin/main` and tags. Identify the latest published stable release
   with `gh release view`. Record the user-selected branches or commits. Use
   current committed `main` when no additional changes were selected. Preserve
   unrelated local work. Create or reuse a `release/vX.Y.0` branch from the
   current remote main, using the next minor version in the branch name.
2. Merge the selected branches and cherry-pick individual commits when
   requested. Include the latest remote main in the candidate before testing.
   Review the resulting range and conflicts. If there are no shippable changes
   since the previous tag, report the existing release. Leave the version
   files at their current development version. Push the release branch to trigger **Build and Test**.
3. Record the full candidate SHA. Find its `build.yml` push run with
   `gh run list --workflow build.yml --branch BRANCH --event push --commit SHA`.
   Watch that run with `gh run watch RUN_ID --exit-status` and confirm both job
   conclusions are successful. Fix or report failures before promotion. A new
   candidate commit needs its own passing run.
4. Fetch main again. If remote main is an ancestor of the tested candidate,
   fast-forward local main with `git merge --ff-only SHA` and push it. If remote main
   advanced outside the candidate, integrate it on the release branch and
   repeat CI before trying again. Preserve any unpublished local main commits
   and use a normal non-force push.
5. On main, review the log and diff from the previous published tag to the
   promoted commit. Put one `- ` bullet per user-visible change in
   `release-notes/TAG.md`. Run
   `python3 scripts/bump_release_version.py --prepare-minor vX.Y.0` for the
   normal minor bump. Use the requested version instead when the maintainer
   explicitly supplies one. Keep `version.txt` and `mlang.toml` synchronized
   and validate them with `python3 scripts/ci_version.py --release-tag TAG`.
   Commit only the version files and notes for this step, using
   [the commit skill](../../../.github/skills/mlacker-commit/SKILL.md), then
   push main.
6. Confirm the pushed main tip and dispatch
   `gh workflow run release.yml --ref main -f candidate_sha=SHA` with the full
   version commit SHA. The workflow reruns CI on this commit, builds the
   installer, then creates the annotated tag and publishes. Watch the run
   through completion. Verify that the published release contains the notes
   and `mlacker-VERSION-macos-arm64.pkg`, and that the remote tag peels to the
   tested SHA. Report the tag, release link, and CI runs.

On retry, reuse a matching branch or a matching version-and-notes commit
already on main. If the current tip changed during publication, review the new
changes and notes before dispatching again. Preserve published releases and
stop on a conflicting tag. A read-only coordinator hands write steps and exact
inputs to the owner while monitoring the relevant runs.
