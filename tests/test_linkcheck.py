from __future__ import annotations

import json
from pathlib import Path

import pytest

from linkcheck import BrokenLink, MarkdownFile, check_file, check_tree, collect_links, check_url


@pytest.fixture()
def md_file(tmp_path: Path) -> MarkdownFile:
    path = tmp_path / "README.md"
    path.write_text(
        "# Title\n\n[good](other.md)\n[bad](missing.md)\n",
        encoding="utf-8",
    )
    return MarkdownFile(path=path, lines=path.read_text(encoding="utf-8").splitlines())


def test_collect_links_positive_and_negative(md_file: MarkdownFile) -> None:
    items = list(collect_links(md_file))
    assert items == [(3, "other.md"), (4, "missing.md")]


def test_check_file_reports_missing(tmp_path: Path) -> None:
    (tmp_path / "other.md").write_text("ok\n", encoding="utf-8")
    md = MarkdownFile(
        path=tmp_path / "README.md",
        lines=["# Title", "", "[good](other.md)", "[bad](missing.md)"],
    )
    broken = list(check_file(md, tmp_path, http_timeout=0.1, http_workers=1))
    assert broken == [BrokenLink(path=str(md.path), line=4, target="missing.md", reason="missing file")]


def test_check_file_valid_link(tmp_path: Path) -> None:
    target = tmp_path / "other.md"
    target.write_text("ok\n", encoding="utf-8")
    md = MarkdownFile(
        path=tmp_path / "README.md",
        lines=["[ok](other.md)"],
    )
    broken = list(check_file(md, tmp_path, http_timeout=0.1, http_workers=1))
    assert broken == []


def test_check_file_heading_fragment(tmp_path: Path) -> None:
    target = tmp_path / "guide.md"
    target.write_text("# Alpha\n\nSome content.\n", encoding="utf-8")
    md = MarkdownFile(
        path=tmp_path / "README.md",
        lines=["[alpha](guide.md#Alpha)", "[missing](guide.md#Omega)"],
    )
    broken = list(check_file(md, tmp_path, http_timeout=0.1, http_workers=1))
    assert broken == [BrokenLink(path=str(md.path), line=2, target="guide.md#Omega", reason="missing heading fragment")]


def test_check_tree_counts_files(tmp_path: Path) -> None:
    (tmp_path / "a.md").write_text("[ok](b.md)\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("ok\n", encoding="utf-8")
    broken, file_count = check_tree(tmp_path, http_timeout=0.1, http_workers=1)
    assert file_count == 2
    assert broken == []


def test_check_url_known_bad_domain() -> None:
    reason = check_url("http://127.0.0.1:1", timeout=0.5)
    assert reason is not None


def test_cli_json_output(tmp_path: Path) -> None:
    from linkcheck.cli import main as cli_main

    (tmp_path / "README.md").write_text("[x](nope.md)\n", encoding="utf-8")
    rc = cli_main(["--json", str(tmp_path)])
    assert rc == 1


def test_cli_happy_path(tmp_path: Path) -> None:
    from linkcheck.cli import main as cli_main

    (tmp_path / "README.md").write_text("[ok](other.md)\n", encoding="utf-8")
    (tmp_path / "other.md").write_text("ok\n", encoding="utf-8")
    rc = cli_main([str(tmp_path)])
    assert rc == 0
