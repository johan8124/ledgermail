---
name: git-publish
description: Publish the local LedgerMail git repo to GitHub when credentials are available; otherwise print exact human-only commands.
---

# Git Publish

## Preconditions

- Run from the project folder with its own `.git` (created by `git init -b main`).
- Confirm `git status --short` has no unexpected files and no secrets.
- Confirm `gh auth status`. If `gh` is not installed or not authenticated, STOP and print:

```
cd C:\Users\DELL\founder-agent-hackathon
git remote add origin https://github.com/<YOUR_USER>/founder-agent-hackathon.git
git branch -M main
git push -u origin main
```

Tell the user to create the empty public repo at <https://github.com/new> first.
Do not invent a GitHub username or claim the push succeeded.

## Automated path (authenticated)

```
git add .
git commit -m "LedgerMail submission"
gh repo create founder-agent-hackathon --public --source=. --remote=origin --push
```

Print the resulting remote URL and mark repo push VERIFIED only if the command succeeds.
