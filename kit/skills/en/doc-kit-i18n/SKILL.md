---
name: doc-kit-i18n
description: Use when English assets must be synced or checked: "update the English assets", "sync English", "bilingual sync", "check the English skeleton", or "i18n".
---

# doc-kit-i18n

Keep doc-kit's Chinese and English assets in step. It compares only the
**kit source** language trees and the message catalog; it does not translate
documents the project has already filled in, and it does not switch a
project's language.

Layout: `kit/**/zh` and `kit/**/en` hold the same assets, and
`tools/doc_kit/messages.py` holds both languages for every message key.

## When to use / when not to

Use after changing `kit/agents`, `kit/docs`, `kit/skills`, `kit/presets` or
`messages.py`, or when the user asks to sync English or check bilingual
integrity.

Do not use:

- To install or upgrade the kit -> run `install.py` in the kit directory.
- To translate a project's own documents -> that is the project's work.

## Steps

1. **Compare file sets.** For `kit/agents`, `kit/docs`, `kit/skills` and each
   `kit/presets/*`, list the relative paths under `zh` and `en` (language
   segment removed) and compare. Report missing or extra files before fixing.
2. **Compare structure.** Same-named files must have the same heading levels
   and fixed sections: the AGENTS core has 10 rules and 9 H2 chapters; the
   conventions template has seven sections; the 24 skeletons use the English
   headings frozen in the design appendix; every skill has only `name` and
   `description` in its frontmatter, and `description` starts with
   `Use when ...`.
3. **Compare message keys.** Walk `messages.MESSAGES`: every key has both `zh`
   and `en`, both non-empty, and the English value contains no CJK.
4. **Scan for leftover Chinese.** English assets (`kit/**/en`) contain no CJK.
   Runtime strings in `install.py` and `tools/doc_kit/*.py` contain no CJK
   outside `messages.py`, comments and docstrings; exceptions live in the test
   allowlist and each needs a reason.
5. **Print the missing list.** Summarize four classes: missing files, missing
   message keys, CJK in English, structure mismatch; give the path and the
   expectation for each. If none, say "bilingual assets are consistent".
6. **Fix the kit source only.** Add the missing English assets or message keys,
   then rerun `python3 -m unittest discover -s tests` and
   `python3 tools/doc_kit/doc_lint.py`.

## Output

- An alignment report: the four problem classes, or a consistency statement.
- English assets and message keys added only in the kit source.

## Common mistakes

- Adding files without matching structure: same name, different chapter names,
  rule numbers or skill trigger phrases.
- Leaving Chinese punctuation or chapter names in English: English projects
  cannot find those sections by profile.
- Updating Chinese assets without English: the two sides drift apart.
- Translating content the project wrote under `docs/`: upgrades never touch
  project documents.
- Running tests without reading the allowlist: a new justified exception
  without a reason makes the next scan fail.

## What not to do

- Do not translate the project's own designs, tasks or test records.
- Do not change the installed project's language (that is
  `install.py --language`).
- Do not commit to git automatically.
