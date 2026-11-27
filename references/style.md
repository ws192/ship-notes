# Release note style

Use these rules whether you are reading CLI output or drafting notes by hand.

## Classification

Read conventional commit prefixes first (`type(scope):` or `type(scope)!:`):

| Prefix | Section |
| --- | --- |
| `feat` | Features |
| `fix` | Fixes |
| `perf` | Performance |
| `docs` / `doc` | Documentation |
| `refactor` | Refactors |
| `test` / `tests` | Tests |
| `build` / `ci` | Build and CI |
| `chore` / `style` | Other |
| `breaking`, or any type with `!`, or a `BREAKING CHANGE:` footer | Breaking changes |

If there is no prefix, classify from the subject:

- "add", "implement", "support" → Features
- "fix", "bug", "patch", "regression" → Fixes
- "refactor", "rename", "cleanup" → Refactors
- "perf", "faster", "optimize" → Performance
- "readme", "docs", "documentation" → Documentation
- "test", "coverage" → Tests
- "ci", "workflow", "github actions" → Build and CI
- "chore", "bump", "deps" → Other

When a GitHub label is available and the title is informal, `bug` maps to Fixes, `enhancement` / `feature` to Features, `documentation` to Documentation, and `breaking-change` to Breaking changes.

## Wording

- One bullet per change. Start with a verb or a short noun phrase: "Add login form", "Handle empty passwords".
- Strip conventional prefixes and a trailing `(#123)` from the sentence; put the PR number at the end of the bullet instead, for example `(#123, @ada)`.
- Do not mention internal ticket-only jargon unless that is all you have.
- Keep typo, lint, and dependency bumps in Other (or Fixes for real typo bugs). Leave them out of Highlights.
- Prefer the pull request title over individual commit subjects when several commits belong to one PR.
- Never invent features, reviewers, or issue links that are not in the history.

## Highlights

At most five bullets. Include every breaking change, then user-visible features, then important fixes. Skip the section when the range is empty or only contains chores.
