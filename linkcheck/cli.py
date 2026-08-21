"""linkcheck CLI."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from linkcheck import BrokenLink, check_tree, find_markdown_files


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="linkcheck",
        description="Recursively check Markdown links and HTTP targets.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=".",
        help="Root directory to scan. Defaults to the current directory.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=8.0,
        help="HTTP timeout in seconds. Defaults to 8.0.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=8,
        help="Concurrent HTTP workers. Defaults to 8.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit JSON instead of human-readable output.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = Path(args.path).resolve()
    if not root.exists() or not root.is_dir():
        print(f"error: {root} is not a directory", file=sys.stderr)
        return 2

    files = list(find_markdown_files(root))
    if not files:
        if args.json:
            print("[]")
        else:
            print(f"No Markdown files found under {root}")
        return 0

    broken, file_count = check_tree(
        root,
        http_timeout=args.timeout,
        http_workers=args.workers,
    )

    if args.json:
        import json

        payload = [
            {
                "path": item.path,
                "line": item.line,
                "target": item.target,
                "reason": item.reason,
            }
            for item in broken
        ]
        print(json.dumps(payload, indent=2))
        return 0 if not broken else 1

    if not broken:
        print(f"OK: {file_count} Markdown files, 0 broken links")
        return 0

    print(f"Found {len(broken)} broken links across {file_count} Markdown files:")
    for item in broken:
        print(f"{item.path}:{item.line}  {item.target}")
        print(f"    reason: {item.reason}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
