# Release mlacker

Use the [mlacker-release skill](.agents/skills/mlacker-release/SKILL.md) to
prepare and publish a release.

1. Create a release branch from main and integrate the selected changes.
2. Push the release branch and verify that **Build and Test** passes on its
   exact commit.
3. Fast-forward main to the passing candidate and push it.
4. Bump the version on main, add bulleted notes since the previous published
   release, then commit and push the version files and notes.
5. Dispatch **Release** on main with that full `candidate_sha`. GitHub reruns
   CI on the version commit, builds the installer, creates the annotated tag,
   and publishes the release.

The branch promotion uses the owner’s GitHub credentials. GitHub Actions
creates the tag and publishes the package after the final tests pass.
