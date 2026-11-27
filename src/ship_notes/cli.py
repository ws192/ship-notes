"""Command-line interface for ship-notes."""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from ship_notes import __version__
from ship_notes.format import render
from ship_notes.generate import generate_notes
from ship_notes.gitutil import GitError
from ship_notes.github import redact


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ship-notes",
        description=(
            "Generate release notes from git commits and, when available, "
            "GitHub pull requests."
        ),
    )
    parser.add_argument(
        "range",
        nargs="?",
        help=(
            "Git revision range such as v1.2.0..v1.3.0, or a single ref "
            "meaning that ref..HEAD. If omitted, uses the latest tag..HEAD, "
            "or the full history if there are no tags."
        ),
    )
    parser.add_argument(
        "--repo",
        default=".",
        help="Path to the git repository (default: current directory).",
    )
    parser.add_argument(
        "--from",
        dest="start",
        metavar="REF",
        help="Start ref (exclusive), as in git log A..B. Alternative to a range argument.",
    )
    parser.add_argument(
        "--to",
        dest="end",
        metavar="REF",
        default=None,
        help="End ref (inclusive). Default: HEAD.",
    )
    parser.add_argument(
        "--title",
        help="Heading to use. Defaults to --version, the end tag, or 'Release notes'.",
    )
    parser.add_argument(
        "--version",
        dest="version_label",
        help="Version name shown in the heading, for example 1.4.0.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "plain", "json"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    parser.add_argument(
        "--highlights",
        type=int,
        default=5,
        metavar="N",
        help="Maximum number of highlight bullets (default: 5; 0 to omit).",
    )
    parser.add_argument(
        "--include-merges",
        action="store_true",
        help="Include merge commits (skipped by default).",
    )
    parser.add_argument(
        "--max-commits",
        type=int,
        default=None,
        metavar="N",
        help="Limit the number of commits read from git log.",
    )
    github = parser.add_mutually_exclusive_group()
    github.add_argument(
        "--github",
        action="store_true",
        help="Look up GitHub pull request titles (requires gh). Default: auto.",
    )
    github.add_argument(
        "--no-github",
        action="store_true",
        help="Do not query GitHub; use commit messages only.",
    )
    parser.add_argument(
        "--version-tool",
        action="version",
        version=f"%(prog)s {__version__}",
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "-V",
        "--tool-version",
        action="version",
        version=f"%(prog)s {__version__}",
        help="Show the ship-notes version and exit.",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    use_github: Optional[bool]
    if args.github:
        use_github = True
    elif args.no_github:
        use_github = False
    else:
        use_github = None

    try:
        notes = generate_notes(
            args.repo,
            range_arg=args.range,
            start=args.start,
            end=args.end,
            title=args.title,
            version=args.version_label,
            include_merges=args.include_merges,
            max_commits=args.max_commits,
            use_github=use_github,
            highlights=args.highlights,
            warn=lambda message: print(redact(message), file=sys.stderr),
        )
        sys.stdout.write(redact(render(notes, args.format)))
    except GitError as exc:
        print(f"ship-notes: {redact(str(exc))}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
