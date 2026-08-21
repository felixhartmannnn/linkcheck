"""linkcheck: recursively check Markdown links and HTTP targets."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import requests

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
HTTP_RE = re.compile(r"https?://[^\s)>]+")

__all__ = [
    "BrokenLink",
    "MarkdownFile",
    "find_markdown_files",
    "collect_links",
    "check_url",
    "check_file",
    "check_tree",
]


@dataclass
class BrokenLink:
    path: str
    line: int
    target: str
    reason: str


@dataclass
class MarkdownFile:
    path: Path
    lines: list[str]

    def line_count(self) -> int:
        return len(self.lines)


def find_markdown_files(root: Path) -> Iterable[MarkdownFile]:
    for path in sorted(root.rglob("*.md")):
        if path.is_file():
            yield MarkdownFile(path=path, lines=path.read_text(encoding="utf-8").splitlines())


def collect_links(md: MarkdownFile) -> Iterable[tuple[int, str]]:
    seen: set[tuple[int, str]] = set()
    for lineno, line in enumerate(md.lines, start=1):
        for match in LINK_RE.finditer(line):
            target = match.group(1)
            if (lineno, target) not in seen:
                seen.add((lineno, target))
                yield lineno, target
        for match in HTTP_RE.finditer(line):
            target = match.group(0)
            if (lineno, target) not in seen:
                seen.add((lineno, target))
                yield lineno, target


def _resolve_target(base: Path, target: str) -> tuple[Path | None, str | None]:
    if target.startswith("http://") or target.startswith("https://"):
        return None, target
    fragment = None
    if "#" in target:
        target, fragment = target.split("#", 1)
    if target.startswith("/"):
        return base.parent / target[1:], fragment
    return (base.parent / target).resolve(), fragment


def check_url(url: str, timeout: float = 8.0) -> str | None:
    if url.startswith("https://github.com") and "/blob/" in url:
        return "GitHub blob URLs often return 200 for missing files; verify manually."
    try:
        response = requests.head(url, allow_redirects=True, timeout=timeout)
        if response.status_code == 405:
            response = requests.get(url, allow_redirects=True, timeout=timeout)
        if response.status_code >= 400:
            return f"HTTP {response.status_code}"
    except requests.RequestException as exc:
        return str(exc)
    return None


def check_file(
    md: MarkdownFile,
    root: Path,
    http_timeout: float = 8.0,
    http_workers: int = 8,
) -> Iterable[BrokenLink]:
    import concurrent.futures

    def _check(item: tuple[int, str]) -> BrokenLink | None:
        lineno, target = item
        path, fragment = _resolve_target(md.path, target)
        if path is None:
            reason = check_url(target, timeout=http_timeout)
            if reason is not None:
                return BrokenLink(path=str(md.path), line=lineno, target=target, reason=reason)
            return None
        if not path.exists():
            return BrokenLink(path=str(md.path), line=lineno, target=target, reason="missing file")
        if path.suffix.lower() == ".md" and fragment:
            if fragment not in path.read_text(encoding="utf-8"):
                return BrokenLink(
                    path=str(md.path),
                    line=lineno,
                    target=target,
                    reason="missing heading fragment",
                )
        return None

    items = list(collect_links(md))
    if not items:
        return []

    results: list[BrokenLink | None] = []
    if http_workers <= 1:
        results = [_check(item) for item in items]
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=http_workers) as executor:
            results = list(executor.map(_check, items))
    return [item for item in results if item is not None]


def check_tree(
    root: Path,
    http_timeout: float = 8.0,
    http_workers: int = 8,
) -> tuple[list[BrokenLink], int]:
    files = list(find_markdown_files(root))
    broken: list[BrokenLink] = []
    checked = 0
    for md in files:
        file_broken = check_file(md, root, http_timeout=http_timeout, http_workers=http_workers)
        if file_broken or list(collect_links(md)):
            checked += 1
        broken.extend(file_broken)
    return broken, len(files)
