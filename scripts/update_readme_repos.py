#!/usr/bin/env python3
"""Update the recent public repositories table in README.md using the GitHub REST API."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path

USERNAME = "roysarvesh"
EXCLUDED = {"roysarvesh"}
MARKER_START = "<!-- REPO_TABLE_START -->"
MARKER_END = "<!-- REPO_TABLE_END -->"


def fetch_public_repos() -> list[dict]:
    url = f"https://api.github.com/users/{USERNAME}/repos?sort=updated&per_page=100"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "roysarvesh-profile-updater",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    repos = [
        r
        for r in data
        if not r.get("private")
        and not r.get("fork")
        and r.get("name") not in EXCLUDED
    ]
    repos.sort(key=lambda r: r.get("pushed_at") or r.get("updated_at") or "", reverse=True)
    return repos[:8]


def build_table(repos: list[dict]) -> str:
    lines = [
        "| Repository | Primary Language | Summary | Updated |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for r in repos:
        name = r["name"]
        html_url = r["html_url"]
        lang = r.get("language") or "Docs / BI"
        desc = (r.get("description") or "Public repository on GitHub.").replace("|", "\\|").strip()
        if len(desc) > 110:
            desc = desc[:107].rstrip() + "..."
        updated_raw = (r.get("pushed_at") or r.get("updated_at") or "")[:10]
        try:
            updated = datetime.strptime(updated_raw, "%Y-%m-%d").strftime("%b %d, %Y")
        except ValueError:
            updated = updated_raw or "—"
        lines.append(f"| [`{name}`]({html_url}) | `{lang}` | {desc} | {updated} |")
    return "\n".join(lines)


def main() -> int:
    readme_path = Path(__file__).resolve().parent.parent / "README.md"
    content = readme_path.read_text(encoding="utf-8")
    if MARKER_START not in content or MARKER_END not in content:
        raise RuntimeError("Missing REPO_TABLE markers in README.md")

    repos = fetch_public_repos()
    table_md = build_table(repos)
    pattern = re.compile(
        rf"{re.escape(MARKER_START)}.*?{re.escape(MARKER_END)}",
        flags=re.DOTALL,
    )
    updated = pattern.sub(
        f"{MARKER_START}\n{table_md}\n{MARKER_END}",
        content,
        count=1,
    )
    readme_path.write_text(updated, encoding="utf-8")
    print(f"Updated README.md with {len(repos)} public repositories.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
