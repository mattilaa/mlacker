---
name: mlacker-release
description: Assemble selected mlacker changes on a release branch, verify CI before promoting them to main, publish the tested version with bulleted notes, then bump the development version.
---

# Release mlacker

1. Fetch `origin/main` and tags. Identify the latest published stable release
   with `gh release view`. Record the user-selected branches or commits. Use
   current committed `main` when no additional changes were selected. Preserve
   unrelated local work. Create or reuse a `release/vVERSION` branch from
   remote main. VERSION is the version intended for this release.
2. Merge the selected branches and cherry-pick individual commits when
   requested. Include the latest remote main in the candidate before testing.
   Review the resulting range and conflicts. If there are no shippable changes
   since the previous tag, report the existing release. Set `version.txt`
   and `mlang.toml` to the version being released on the release branch.
   Push the release branch to trigger **Build and Test**.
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
5. Promote the passing release commit to main and push it. Review the log and
   diff from the previous published tag. Write one `- ` bullet per
   user-visible change in `release-notes/vVERSION.md`. Run
   `python3 scripts/ci_version.py --release-tag vVERSION` and push the
   release notes with the promoted commit.
6. Dispatch `gh workflow run release.yml --ref main -f candidate_sha=SHA`
   with the full current main SHA. The workflow reruns CI, builds the
   installer, creates the annotated tag, then publishes the release. Watch it
   through completion. Verify the release notes, installer, and that the tag
   peels to the tested SHA.
7. Only after verifying publication, bump the development patch version by
   one in `version.txt` and `mlang.toml`. For example, after publishing
   `0.4.1`, set both files to `0.4.2`. Run
   `python3 scripts/bump_release_version.py --release-tag vVERSION` and
   `python3 scripts/ci_version.py`. Commit and push the version bump to main
   separately from the release commit. Use owner credentials when branch rules
   require them.

On retry, reuse a matching branch or release notes already on main. If the
current tip changed during publication, review the new changes and notes
before dispatching again. Preserve published releases and stop on a
conflicting tag. A read-only coordinator hands write steps and exact inputs
to the owner while monitoring the relevant runs.
