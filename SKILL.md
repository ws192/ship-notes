---
name: ship-notes
description: Generate clear release notes from git commits and GitHub pull requests. Use when the user asks for release notes, a changelog, a release summary, or what changed between versions or tags.
license: MIT
compatibility: Requires git. The bundled CLI needs Python 3.9+. Optional GitHub CLI (gh) for pull request titles.
metadata:
  version: "0.1.0"
---

# ship-notes

Draft release notes from git history. Prefer the bundled CLI. If it is not installed, follow the manual steps below.

## When you start

1. Confirm the repository path and the revision range. If the user names a version or tag, use it. If they say "since the last release", use the latest tag..HEAD.
2. Do not invent changes. Only describe commits and pull requests that are in the range.
3. Write for someone who is about to ship or read a changelog, not as a raw commit dump.

## Preferred path: the CLI

If `ship-notes` is on `PATH`, or you can run `python -m ship_notes` from a checkout of this project:

```bash
ship-notes --repo <path> [<range>]
```

Range examples: `v1.2.0` (means `v1.2.0..HEAD`), `v1.2.0..v1.3.0`.

Useful flags:

- `--from REF` and `--to REF` as an alternative to a range argument
- `--version 1.3.0` or `--title "..."` for the heading
- `--format markdown` (default), `plain`, or `json`
- `--no-github` to skip pull request lookup; `--github` to force it (needs `gh`)
- `--highlights 0` to omit the highlights section

Show the command output as the draft. You may lightly edit wording for clarity, but do not add work that is not in the output. If the CLI exits non-zero, read stderr and either correct the range or use the manual path.

## Manual path

1. Resolve the range the same way the CLI does:
   - `A..B` or `A...B` as given
   - a single ref `A` means `A..HEAD`
   - otherwise the latest tag reachable from HEAD (`git tag --merged HEAD --sort=-v:refname`) through HEAD, or the full history if there are no tags
2. Collect commits:

```bash
git -C <repo> log --no-merges --date=short --format='%h%n%s%n%b%n---' <from>..<to>
```

3. If the remote is GitHub and `gh` is available, extract PR numbers from subjects (`(#123)` or `Merge pull request #123`) and run:

```bash
gh pr view <n> --repo <owner>/<repo> --json number,title,body,author,url,labels
```

If `gh` fails, continue with commits only. Never print tokens or credentials.

4. Group and write notes following [references/style.md](references/style.md). Collapse multiple commits from the same pull request into one bullet. Prefer the PR title when you have it.

## Output

Use this structure unless the user asks for something else:

- A title (the version if known, otherwise "Release notes")
- The range and a short count of commits / pull requests
- Highlights: breaking changes first, then the most user-visible features or fixes. Omit the section if nothing stands out.
- Grouped sections: Breaking changes, Features, Fixes, Performance, Documentation, Refactors, Tests, Build and CI, Other. Omit empty sections.

Each bullet is one change, written as a concise user-facing sentence. Mention the PR number when you have it. Do not put typo fixes and chores in Highlights.

## Edge cases

- Empty range: say there are no changes in that range. Do not fabricate entries.
- Uncertain range: ask, or default to latest tag..HEAD and state that default.
- Mixed conventional and informal messages: classify with the rules in [references/style.md](references/style.md). Drop `feat:` / `fix:` prefixes and rewrite the subject so it reads cleanly.
