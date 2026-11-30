# Release mlacker

Use the [mlacker-release skill](.agents/skills/mlacker-release/SKILL.md) to
prepare and publish a release.

1. Create a release branch from main and integrate the selected changes.
2. Push the release branch and verify that **Build and Test** passes on its
   exact commit.
3. Fast-forward main to the passing candidate and push it.
4. Add bulleted notes since the previous published release and commit them
   with the promoted release commit. Keep both version files at the version
   being released (for example, `0.4.1` for `v0.4.1`).
5. Dispatch **Release** on main with that full `candidate_sha`. GitHub reruns
   CI on the versioned release commit, builds the installer, creates the
   annotated tag, and publishes the release.
6. After verifying the published release, separately bump the development
   patch version in `version.txt` and `mlang.toml` (for example, from `0.4.1`
   to `0.4.2`), then commit and push that version bump.

The branch promotion uses the owner’s GitHub credentials. GitHub Actions
creates the tag before publishing the package, after the final tests pass.
The development version bump happens only after publication is verified.
