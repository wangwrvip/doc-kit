---
name: doc-kit-release
description: Use when a release is being made: "cut a release", "publish a new version", "bump the version", "write release notes", "tag it", or "release".
---

# doc-kit-release

Turn "the work is done" into "a version was released": decide whether a bump is
warranted, write the notes, run the release gate, and tag only after
confirmation. The project documents own the version and release rules; this
skill owns the order and the confirmation points.

Project-root files (`VERSION`, `CHANGELOG.md`, `.github/`) use the full project
path; document paths stay relative to the documents root.

## When to use / when not to

Use when preparing a release, bumping the version, filling in release notes, or
tagging a build.

Do not use:

- For documentation or test-example changes only -> no version bump; finish
  with `doc-kit-sync`.
- Before the tests and lint pass -> fix them first, then release.
- To deploy or ship artifacts without release bookkeeping -> follow the
  project's own build process.

## Steps

1. **Decide whether the version moves.** Only application code or
   configuration changes count; documentation and test examples do not. The
   single source of truth is `VERSION`, using semantic versioning
   (`major.minor.patch`); breaking changes bump the major version.
2. **Ask the user first.** Whether to bump, which number, and whether the
   commit contains only release work are all the user's calls. Bump once per
   commit.
3. **Update `CHANGELOG.md`.** Move the `Unreleased` entries under the new
   version, saying what changed, why, and how it was verified; group them as
   Added / Changed / Fixed / Removed. The format follows the file header.
4. **Run the release gate.** Full test suite, `doc_lint.py`, `doc_symbols.py`,
   then `python -m build`; check that artifact filenames carry the new version
   and contain every asset. Any failure stops the release.
5. **Check the release list.** Clean worktree, CI green on the target commit,
   README and design documents in sync; any platform that needs manual
   verification (for example real Windows hardware) leaves a record in the test
   records, or says it was not done.
6. **Tag only after confirmation.** The tag is `v<version>` and must match
   `VERSION`. Pushing the branch, pushing the tag, and creating the release are
   three separate outward actions, each confirmed by the user. The repository's
   release workflow validates the version on the tag and builds the artifacts.
7. **Wrap up.** After the release, use `doc-kit-sync` to record the version, the
   tag, the release link, and the verification results.

## Output

- The bumped `VERSION` and its `CHANGELOG.md` entry.
- The gate commands and their results (tests, lint, symbols, build artifacts).
- The tag / release the user approved, plus one progress entry.

## Common mistakes

- Bumping the version after a docs-only change: the number stops meaning
  anything.
- Tagging before the changelog is written: the release record disagrees with
  the code.
- Not checking artifact versions: the published package is still the old one.
- Treating push and tag as one confirmation: they are separate outward actions.
- Releasing over failing tests: the gate is not a suggestion.

## What not to do

- Do not commit, tag, push, or create a release automatically.
- Do not decide the version number or release scope for the user.
- Do not change product code just to make the gate pass; fix it through the
  proper flow, then release again.
