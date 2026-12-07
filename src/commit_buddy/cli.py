"""CLI entry point for commit-buddy."""

import argparse
from pathlib import Path
import sys
from typing import Callable

from .git_utils import GitError, commit_staged, get_staged_changes
from .heuristics import suggest_commit_messages
from .llm import suggest_with_llm


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="commit-buddy",
        description="Suggest 3 conventional commit messages from staged git changes.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Print suggestions without running git commit.")
    parser.add_argument("--yes", "-y", action="store_true", help="Auto-select the first suggestion and commit.")
    parser.add_argument("--llm", action="store_true", help="Use the selected LLM provider with heuristic fallback.")
    parser.add_argument("--llm-provider", choices=("gemini", "openai"), default="gemini", help="LLM provider used with --llm (default: gemini).")
    parser.add_argument("--diff-file", help="Read diff from a file instead of `git diff --cached`.")
    parser.add_argument("--cwd", help="Run git commands inside this directory.")
    return parser


def main(
    argv: list[str] | None = None,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
    llm_fn: Callable[..., list[str]] = suggest_with_llm,
) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cwd = Path(args.cwd) if args.cwd else None

    if args.diff_file:
        diff_path = Path(args.diff_file)
        if not diff_path.is_file():
            print(f"Error: Diff file not found: {diff_path}", file=sys.stderr)
            return 2
        diff_text = diff_path.read_text(encoding="utf-8")
        name_status = None
    else:
        try:
            diff_text, name_status = get_staged_changes(cwd=cwd)
        except GitError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    suggestions: list[str] | None = None
    if args.llm:
        try:
            if args.llm_provider == "gemini":
                suggestions = llm_fn(diff_text, cwd)
            else:
                suggestions = llm_fn(diff_text, cwd, provider=args.llm_provider)
        except RuntimeError as exc:
            print(f"Warning: {exc} Falling back to local heuristics.", file=sys.stderr)

    if not suggestions:
        suggestions = suggest_commit_messages(diff_text, name_status=name_status)

    for idx, msg in enumerate(suggestions, start=1):
        print_fn(f"  {idx}. {msg}")

    if args.dry_run or args.diff_file:
        return 0

    if args.yes:
        chosen = suggestions[0]
    else:
        try:
            choice = input_fn("Pick [1-3], (e)dit, or (q)uit: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\nCancelled.", file=sys.stderr)
            return 1

        if choice in ("q", "quit", ""):
            print_fn("Commit cancelled.")
            return 0
        if choice == "e":
            chosen = input_fn("Enter commit message: ").strip()
            if not chosen:
                print("Error: Empty commit message.", file=sys.stderr)
                return 1
        elif choice in ("1", "2", "3"):
            chosen = suggestions[int(choice) - 1]
        else:
            print(f"Error: Invalid choice '{choice}'.", file=sys.stderr)
            return 2

    try:
        out = commit_staged(chosen, cwd=cwd)
    except GitError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if out:
        print_fn(out)
    else:
        print_fn(f"Committed: {chosen}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
