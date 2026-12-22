# Agent Notes

## Project Workflow

Use `uv` for dependency management, local execution, tests, locking, and builds.

Common commands:

```sh
uv sync
uv run pytest
uv run stackshot input.html -o output.png
uv build
```

HTML and Markdown rendering require Playwright Chromium:

```sh
uv run playwright install chromium
```

PowerPoint conversion requires LibreOffice or `soffice` on `PATH`.

## Implementation Notes

`stackshot` renders input files into frame images and stitches them into one vertical PNG.

- Markdown is converted to styled HTML, then rendered by Playwright.
- HTML is rendered by Playwright. Multi-slide HTML decks using `.slide` elements are captured one slide state at a time.
- PDF pages are rendered with PyMuPDF.
- PPT/PPTX files are converted to PDF with LibreOffice, then rendered as PDF pages.

Keep format-specific behavior in `src/stackshot/adapters/` so adapters remain independently testable.

## Agent skills

### Issue tracker

GitHub Issues in `coletangsy/stackshot` are the issue tracker. See `docs/agents/issue-tracker.md`.

### Domain docs

This repo uses a single-context domain-doc layout. See `docs/agents/domain.md`.

## Documentation

- [README](README.md) is the command and format support entry point.
- [ARCHITECTURE.md](ARCHITECTURE.md) describes adapters, rendering engines, layout manifests, and stitching.
- [CHANGELOG.md](CHANGELOG.md) records delivered behavior and documentation changes.
- Update `ARCHITECTURE.md` when supported formats, rendering engines, layout semantics, or output contracts change. Update `CHANGELOG.md` for user-visible or operator-visible changes.

## Repository language

Use Hong Kong Traditional Chinese for conversation unless the user requests another language.

Always write all repository content in English. This includes file and branch names, code identifiers, comments, documentation, changelogs, templates, test descriptions, user-facing text, issues, commit messages, pull requests and reviews.

Preserve exact quotations, source data and externally defined identifiers when accuracy depends on the original wording. Write any accompanying explanation in English.

## GitHub issue tracking

Follow the user's authorization for each action. These instructions do not authorize commits, remote changes, merges or deployments.

1. Read the README, relevant code, tests and local instructions. Check `git status --short --branch` and verify the remote, account and default branch.
2. For features and bug fixes, reuse or create [an issue](.github/ISSUE_TEMPLATE/task.md) and confirm the expected behavior, acceptance criteria and verification steps before branching. Documentation-only, maintenance-only and configuration-only changes may skip issue creation. Without an issue, keep the task branch prefix, omit the issue number and remove issue placeholders and closing keywords from the PR.
3. Verify the personal owner login. Include `--assignee OWNER` in `gh issue create` and same-repository `gh pr create`. Check `gh issue view N --json assignees` or `gh pr view N --json assignees`. If missing, use `gh issue edit N --add-assignee OWNER` or `gh pr edit N --add-assignee OWNER` and verify again. Preserve other assignees. Report any unauthorized write as pending.

### Work on a feature branch

1. Start from the latest remote default branch. Use `feature/<short-description>` or include the issue number when tracked, for example `feature/42-export-csv`. Never work directly on the default branch.
2. For work that will resolve the issue on merge, use **Development → Create a branch** on the issue and check out that branch locally. Verify the link. For partial work, use an unlinked feature branch so the issue can stay open.
3. Keep the diff focused. Preserve unrelated edits and exclude credentials, local settings and private data. Add a focused check for changed behavior, run the applicable project checks and review both staged and unstaged diffs.

### Open and verify the pull request

1. Target the default branch unless the project specifies an integration branch. Use the [PR template](.github/pull_request_template.md), include test evidence and remaining risks, and verify the owner is assigned to the PR.
2. Put one `Closes #42` line per completed issue in the PR body when merging into the default branch meets all acceptance criteria. Replace the example number and remove any unused placeholder.
3. Use `Refs #42` for partial work, integration PRs or pending release, deployment or acceptance checks. Verify the PR's Development section lists only issues intended to close. Check for automatic links from branches and closing keywords in commits.
4. After merge, verify the merge SHA, issue states and closure reasons. Run `python3 .github/scripts/cleanup-merged-branch.py N` from a trusted checkout with the PR number. Review the origin, branch and SHA. Repeat with `--apply` only when remote cleanup is authorized. Report deletion or retention. Leave local branches and worktrees alone unless cleanup was requested.
5. Report what was verified locally, on GitHub and in any deployed environment separately. Record the PR and required acceptance evidence on the issue. Close it as `completed` only after every criterion passes. Otherwise leave it open with the next step.

## Local maintenance checks

Use authenticated GitHub CLI, Git and Python 3.9+ from the repository root. Web-created items need a separate assignment check. Keep automatic head branch deletion off. The local command skips forks, protected or changed tips and open PR dependencies. Its SHA lease protects newer commits. Run `python3 -B .github/scripts/test_cleanup.py` after changes to cleanup.
