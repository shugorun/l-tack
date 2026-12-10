#!/usr/bin/env python3
"""Add one row to evidence.tsv, only after the citation and the quote pass.

Prints the new id, such as E12. Nothing is written when a check fails.

  python scripts/add_evidence.py --run 2026-12-10-continual-learning --paper arXiv:2401.05605 \
      --title "Scaling Laws for Forgetting When Fine-Tuning Large Language Models" \
      --claim "In LoRA fine-tuning, performance and forgetting are inversely linear" \
      --quote "we identify a strong inverse linear relationship between ..." --location "page 1"
"""
from __future__ import annotations

import argparse
import re
import sys

from litlib import fulltext_path, load_cache, parse_id, quote_in_text, read_tsv, repo_root, utf8_stdio, verify_citation
from records import EVIDENCE_COLUMNS


def clean(s: str) -> str:
    return " ".join(s.split())


def main() -> int:
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo")
    ap.add_argument("--run", required=True, help="run folder name, such as 2026-12-10-continual-learning")
    ap.add_argument("--paper", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--claim", required=True)
    ap.add_argument("--quote", required=True)
    ap.add_argument("--location", required=True)
    args = ap.parse_args()
    repo = repo_root(args.repo)
    pid = parse_id(args.paper)
    ok, msg = verify_citation(repo, load_cache(repo), pid, args.title)
    if not ok:
        print(f"[NG] citation: {msg}")
        return 1
    text = repo / fulltext_path(pid)
    if not text.exists():
        print(f"[NG] full text not on disk; run fetch_paper.py {pid}")
        return 1
    found, qmsg = quote_in_text(args.quote, text.read_text(encoding="utf-8"))
    if not found:
        print(f"[NG] quote: {qmsg}")
        return 1
    path = repo / "evidence.tsv"
    header, rows = read_tsv(path) if path.exists() else (EVIDENCE_COLUMNS, [])
    if header != EVIDENCE_COLUMNS:
        print("[NG] evidence.tsv has the wrong header; run check_records.py")
        return 1
    for r in rows:
        if r["paper"] == str(pid) and clean(r["quote"]) == clean(args.quote) and r["run"] == args.run:
            print(f"{r['id']} (already recorded)")
            return 0
    n = max((int(m.group(1)) for r in rows if (m := re.fullmatch(r"E(\d+)", r["id"]))), default=0) + 1
    cells = [f"E{n}", args.run, args.claim, str(pid), args.title, fulltext_path(pid), args.quote, args.location]
    with path.open("a", encoding="utf-8", newline="\n") as f:
        if not rows and not path.exists():
            f.write("\t".join(EVIDENCE_COLUMNS) + "\n")
        f.write("\t".join(clean(c) for c in cells) + "\n")
    print(f"E{n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
