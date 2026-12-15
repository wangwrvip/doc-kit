---
name: doc-kit-release
description: Use when a release is being made: "cut a release", "publish a new version", "bump the version", "write release notes", "tag it", or "release".
---

# doc-kit-release

Release a version through the gates: decide whether to bump, write release notes, run checks, and tag after confirmation.

Documentation paths are relative to the docs root; project-root files (`AGENTS.md`, `CLAUDE.md`, `tools/doc_kit/...`) are written relative to the project root.

## When to use / when not to use

Use: the user says "cut a release", "publish a new version", "bump the version", "write release notes", or "tag it".
Do not use: docs-only or test-example-only changes (no version bump), or unfinished checks (fix them first).

## Process

1. Decide whether to bump: only app code or config changes qualify; `VERSION` is the single source; ask the user whether and how much to bump; bump once per commit.
2. Update `CHANGELOG.md`: move Unreleased into the new version section with what changed, why, and verification results.
3. Run gates: full tests, `doc_lint.py`, `doc_symbols.py`, build artifacts (e.g. `pip wheel . -w /tmp/dockit-dist --no-deps`) and verify them.
4. Verify the checklist: clean worktree, green CI on the target commit, README and design docs synced.
5. Tag (`v<version>` matching `VERSION`) only after confirmation; pushing the branch, pushing the tag, and creating a Release each need separate user confirmation; `.github/workflows/release.yml` validates and builds on tags.
6. Wrap up with `doc-kit-sync`: record version, tag, Release link, and verification results.

## Output

- Bumped `VERSION` and `CHANGELOG.md`, gate results, confirmed tag/Release.

## Common mistakes

- Bumping after doc-only changes; tagging before CHANGELOG; wrong artifact version; skipping failed tests; merging push/tag consent into one.

## What not to do

- Do not auto-commit, auto-tag, auto-push, or auto-create a Release; do not choose the version for the user.
