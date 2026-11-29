---
name: mlacker-release-check
description: Verify the candidate version, release notes, and GitHub build and test results for the exact mlacker release branch commit.
---

# Check the release candidate

Record the full remote `release/vX.Y.0` branch SHA. At that commit,
`python3 scripts/ci_version.py --release-tag vX.Y.0` must succeed, and
`release-notes/vX.Y.0.md` must contain reviewed bullets.

If the **Release** workflow was dispatched, monitor that run. Confirm that it
is for the recorded SHA on the candidate branch and that both **Versioning
checks** and **Build and test (macOS)** in its test gate pass. Before dispatch,
the **Build and Test** push run for the same SHA can show readiness.

Report the version, SHA, run URL, and any failed or cancelled job. If a fix
changes the candidate, record the new SHA and dispatch for that commit.
