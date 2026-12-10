#!/usr/bin/env python3
"""Print the l-tack commit this copy of the harness was built from.

A git checkout prints `git rev-parse HEAD`, with `-dirty` when it has
uncommitted changes. An installed plugin prints the commit from its install path.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    if (ROOT / ".git").exists():
        sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout.strip()
        print(sha + ("-dirty" if dirty else ""))
        return 0
    installed = Path.home() / ".claude" / "plugins" / "installed_plugins.json"
    if installed.exists():
        for entries in json.loads(installed.read_text(encoding="utf-8")).get("plugins", {}).values():
            for e in entries:
                if Path(e.get("installPath", "")).resolve() == ROOT and e.get("gitCommitSha"):
                    print(e["gitCommitSha"])
                    return 0
    if re.fullmatch(r"[0-9a-f]{7,40}", ROOT.name):
        print(ROOT.name)
        return 0
    print("unknown")
    return 1


if __name__ == "__main__":
    sys.exit(main())
