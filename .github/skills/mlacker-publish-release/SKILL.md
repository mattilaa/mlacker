---
name: mlacker-publish-release
description: Publish and verify a requested mlacker minor release from its release branch after the exact commit passes GitHub CI.
---

# Publish and verify the release

Use [the preparation skill](../mlacker-version-tag/SKILL.md) and
[candidate checks](../mlacker-release-check/SKILL.md). When the maintainer
requests publication, dispatch **Release** on the candidate branch with the
full `candidate_sha`. Leave the legacy draft inputs empty.

```sh
gh workflow run release.yml --ref release/vX.Y.0 -f candidate_sha=SHA
```

A read-only coordinator provides those inputs and the workflow URL to the
maintainer. Monitor the run for that SHA through the test gate and installer
job. Verify the release is published, its notes include the prepared bullets,
the tag resolves to the candidate SHA, and the release contains
`mlacker-X.Y.0-macos-arm64.pkg`. Report the release and run links.

If the installer or upload fails, rerun for the same candidate if it is still
current. A conflicting tag or existing draft requires maintainer review.
