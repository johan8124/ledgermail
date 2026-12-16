---
description: Publish the LedgerMail repo to GitHub, or list exact commands if gh is unavailable.
---

# /publish

1. Invoke the `git-publish` skill.
2. If `gh` is authenticated, run its automated path and print the remote URL.
3. If not, print the three manual commands from the skill and mark repo push HUMAN REQUIRED.
4. Never create a repo or push without credentials; never claim a push that did not happen.
