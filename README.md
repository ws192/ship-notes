# ship-notes

Generate release notes from git commits and, when it is available, GitHub pull request titles.

The repository is both a small command-line tool and an [Agent Skill](https://agentskills.io/specification). You can run the CLI yourself, or point a coding agent at the skill so it drafts notes the same way.

## Install

Python 3.9+ and `git` are required. The GitHub CLI (`gh`) is optional; without it, notes are built from commit messages only.

```bash
pip install git+https://github.com/ws192/ship-notes.git
```

From a checkout:

```bash
pip install -e ".[dev]"
```

You can also run the tool without installing it onto your system Python:

```bash
python -m pip install -e .
python -m ship_notes --help
```

## CLI

By default the range is the latest tag through `HEAD`. A single ref means that ref through `HEAD`. `A..B` is the usual git meaning: commits reachable from `B` but not from `A`.

```bash
# Since the latest tag
ship-notes

# From a tag or revision to HEAD
ship-notes v0.1.0

# Between two tags
ship-notes v0.1.0..v0.2.0

# Same range, flag form
ship-notes --from v0.1.0 --to v0.2.0 --version 0.2.0

# Commit messages only
ship-notes --no-github

# Machine-readable output
ship-notes --format json
```

Other useful flags: `--repo PATH`, `--title TEXT`, `--format markdown|plain|json`, `--highlights N` (use `0` to omit the section), `--include-merges`, and `--github` to force a pull request lookup.

The CLI looks up pull requests only when `gh` is installed, the `origin` remote points at GitHub, and commit subjects contain a PR number such as `(#42)` or `Merge pull request #42`. A failed lookup is a warning, not a hard error. The tool does not send telemetry and will not print tokens.

### Sample output

```markdown
# 0.2.0

Compare: v0.1.0..v0.2.0 (7 commits, 1 pull request)

## Highlights

- Rename /users to /accounts
- Add forgotten logout button
- Fixed crash on logout (#42)
- Cache session tokens

## Breaking changes

- Rename /users to /accounts

## Features

- Add forgotten logout button

## Fixes

- Fixed crash on logout (#42)
- Typo in error message

## Performance

- Cache session tokens

## Tests

- Cover logout path

## Other

- Bump dev tools
```

A checked-in copy of this example lives in [examples/sample-release-notes.md](examples/sample-release-notes.md). The history that produces it is built in the test fixtures.

## Using the skill

The skill pack is `SKILL.md` plus [references/style.md](references/style.md). Copy them into the skills directory your agent already uses, keeping the folder name `ship-notes` so it matches the skill `name`.

Claude Code (user-wide):

```bash
mkdir -p ~/.claude/skills/ship-notes
cp SKILL.md ~/.claude/skills/ship-notes/
cp -r references ~/.claude/skills/ship-notes/
```

Project-local Claude Code:

```bash
mkdir -p .claude/skills/ship-notes
cp SKILL.md .claude/skills/ship-notes/
cp -r references .claude/skills/ship-notes/
```

Other agents that follow the Agent Skills layout can use the same files, for example under `.agents/skills/ship-notes/`. After that, ask the agent to draft release notes for a tag or revision range. If the CLI is installed, the skill tells the agent to run it and treat the output as the draft.

## How grouping works

Conventional commits (`feat:`, `fix:`, `docs:`, `perf:`, and so on) are grouped into sections. A `!` after the type, or a `BREAKING CHANGE:` footer, goes under Breaking changes. Informal subjects are classified with simple word heuristics. Several commits that point at the same pull request collapse into one bullet, and the PR title is used when it can be fetched.

## Tests

```bash
pip install -e ".[dev]"
pytest -q
```

## License

[MIT](LICENSE)
