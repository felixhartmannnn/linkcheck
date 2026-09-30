# linkcheck

Recursively scan Markdown documentation for broken local links and unreachable HTTP targets.

## About

`linkcheck` walks a documentation tree, extracts Markdown links and bare URLs, then checks:

- whether referenced files exist
- whether `.md` heading fragments resolve to real headings
- whether HTTP URLs return success status codes

It is intended for docs repositories, README-heavy projects, and CI quality gates.

## Features

- Recursive `.md` discovery under any root directory
- Positive and negative link extraction, with per-line reporting
- File-existence validation for relative and root-relative links
- Heading-fragment validation inside linked Markdown files
- Concurrent HTTP checks with `--workers`
- JSON output via `--json` for CI tooling
- Headless-friendly CLI returning exit code `0` or `1`

## Installation

```bash
git clone https://github.com/felixhartmannnn/linkcheck.git
cd linkcheck
python -m pip install -e .
```

## Usage

```bash
linkcheck docs/

linkcheck --timeout 4 --workers 4 README.md

linkcheck --json docs/ | jq .
```

Exit codes:

- `0` — all links are valid
- `1` — one or more broken links were found
- `2` — invalid input, such as a missing root directory

## Project structure

```
linkcheck/
  README.md
  pyproject.toml
  linkcheck/
    __init__.py
    cli.py
  tests/
    test_linkcheck.py
```

## Topics

cli, python, markdown, documentation, link-checker, ci, developer-tools

## Repository

https://github.com/felixhartmannnn/linkcheck
