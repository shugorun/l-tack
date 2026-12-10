#!/usr/bin/env python3
"""Count what the records show, one TSV row per run, for comparing harness versions.

These numbers describe the process, not the research's worth. The human
judges novelty and effect; the counts show where a run spent its effort.

  python scripts/metrics.py            # every run
  python scripts/metrics.py --run runs/<dir>
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

from litlib import read_tsv, repo_root, utf8_stdio
from records import SHA_RE, sections, state_of

COLUMNS = ["run", "l-tack", "needs", "candidates", "baseline", "mech_per_candidate", "continue", "hold", "reject",
           "evidence_rows", "papers_cited", "searches", "feedback_advance", "feedback_hold", "feedback_drop"]


def run_row(repo: Path, run: Path, evidence: list[dict[str, str]], feedback: list[dict[str, str]]) -> list[str]:
    inp = run / "input.md"
    m = SHA_RE.search(inp.read_text(encoding="utf-8")) if inp.exists() else None
    cands = sections(run / "candidates.md", "C")
    states = Counter(state_of(c.get("Status")) for c in cands)
    mech = sum(len(c.fields.get("Mechanism", [])) for c in cands) / len(cands) if cands else 0
    ev = [r for r in evidence if r["run"] == run.name]
    searches = run / "searches.tsv"
    verdicts = Counter(r["verdict"] for r in feedback if r["run"] == run.name)
    return [
        run.name, m.group(1)[:12] if m else "?", str(len(sections(run / "needs.md", "N"))), str(len(cands)),
        str(len(sections(run / "baseline.md", "B"))), f"{mech:.2f}", str(states["continue"]), str(states["hold"]), str(states["reject"]),
        str(len(ev)), str(len({r["paper"] for r in ev})),
        str(len(read_tsv(searches)[1])) if searches.exists() else "0",
        str(verdicts["advance"]), str(verdicts["hold"]), str(verdicts["drop"]),
    ]


def main() -> int:
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo")
    ap.add_argument("--run")
    args = ap.parse_args()
    repo = repo_root(args.repo)
    evidence = read_tsv(repo / "evidence.tsv")[1] if (repo / "evidence.tsv").exists() else []
    feedback = read_tsv(repo / "feedback.tsv")[1] if (repo / "feedback.tsv").exists() else []
    runs = [repo / args.run] if args.run else sorted(p for p in (repo / "runs").glob("*") if p.is_dir())
    print("\t".join(COLUMNS))
    for run in runs:
        print("\t".join(run_row(repo, run, evidence, feedback)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
