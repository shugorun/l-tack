#!/usr/bin/env python3
"""Check that cited papers exist and that their real titles match the record.

LLMs write papers that do not exist and ids that belong to another paper.
Run this before adding a row to evidence.tsv. check_records.py runs the same
check on every row.

  python scripts/verify_citations.py arXiv:2404.10844 --title "The title as you will record it"
  python scripts/verify_citations.py --all
"""
from __future__ import annotations

import argparse
import sys

from litlib import load_cache, parse_id, read_tsv, repo_root, utf8_stdio, verify_citation


def main() -> int:
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paper", nargs="?")
    ap.add_argument("--title")
    ap.add_argument("--all", action="store_true", help="check every row of evidence.tsv")
    ap.add_argument("--repo")
    args = ap.parse_args()
    repo = repo_root(args.repo)
    cache = load_cache(repo)
    if args.all:
        _, rows = read_tsv(repo / "evidence.tsv")
        pairs = sorted({(r["paper"], r["title"]) for r in rows})
    elif args.paper:
        pairs = [(args.paper, args.title or "")]
    else:
        ap.error("give a paper id or --all")
    bad = 0
    for paper, title in pairs:
        try:
            ok, msg = verify_citation(repo, cache, parse_id(paper), title)
        except ValueError as e:
            ok, msg = False, str(e)
        except Exception as e:  # noqa: BLE001
            print(f"[ERROR] {paper}: could not reach the API: {e}")
            return 2
        bad += not ok
        print(f"[{'OK' if ok else 'NG'}] {paper}: {msg}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
