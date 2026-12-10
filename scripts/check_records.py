#!/usr/bin/env python3
"""Check a research repository's records. Trusts no verdict an agent wrote.

Every evidence row is checked from scratch: the paper exists, its real title
matches, the full text is on disk, and the quote appears in that full text.
With --run, the run folder is checked too: the harness version, the shape of
needs and candidates, that another vendor judged each candidate, that every
[E#] reference resolves, and the blind key.

  python scripts/check_records.py                       # evidence and logs
  python scripts/check_records.py --run runs/<dir>      # plus one run, as far as it got
  python scripts/check_records.py --run runs/<dir> --final
Exit 0 when nothing failed, 1 otherwise.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

from litlib import fulltext_path, load_cache, parse_id, quote_in_text, read_tsv, repo_root, utf8_stdio, verify_citation
from records import (
    BLIND_COLUMNS, DECISION_COLUMNS, EVIDENCE_COLUMNS, FEEDBACK_COLUMNS, FEEDBACK_VERDICTS, HARNESS_COLUMNS,
    HARNESS_VERDICTS, LENSES, RUN_FILES, SHA_RE, STATES, evidence_refs, family, sections, state_of,
)


# Words that would reveal where an idea came from. blind.md is written in the human's language,
# so the Japanese word for "harness" is listed too, escaped to keep this file in English.
LEAK_RE = r"(?<![A-Za-z0-9])[CB][0-9]+(?![0-9])|harness|baseline|\u30cf\u30fc\u30cd\u30b9|Claude|Codex"


class Report:
    def __init__(self) -> None:
        self.bad: list[str] = []
        self.ok = 0

    def check(self, cond: bool, where: str, msg: str) -> bool:
        if cond:
            self.ok += 1
        else:
            self.bad.append(f"[NG] {where}: {msg}")
        return cond


def check_header(rep: Report, path: Path, columns: list[str]) -> list[dict[str, str]]:
    if not path.exists():
        return []
    header, rows = read_tsv(path)
    rep.check(header == columns, path.name, f"header must be {' | '.join(columns)}, got {' | '.join(header)}")
    return rows


def check_evidence(rep: Report, repo: Path, rows: list[dict[str, str]], wanted: set[str] | None, offline: bool) -> dict[str, bool]:
    cache = load_cache(repo)
    status: dict[str, bool] = {}
    seen: set[str] = set()
    for r in rows:
        eid = r["id"]
        where = f"evidence.tsv {eid}"
        rep.check(eid not in seen, where, "duplicate id")
        seen.add(eid)
        if wanted is not None and eid not in wanted:
            continue
        good = rep.check(bool(r["claim"].strip()), where, "empty claim")
        try:
            pid = parse_id(r["paper"])
        except ValueError as e:
            status[eid] = rep.check(False, where, str(e))
            continue
        try:
            cited, msg = verify_citation(repo, cache, pid, r["title"], offline)
        except Exception as e:  # noqa: BLE001
            cited, msg = False, f"could not reach the API: {e}"
        good &= rep.check(cited, where, f"citation: {msg}")
        good &= rep.check(r["fulltext"] == fulltext_path(pid), where, f"fulltext must be {fulltext_path(pid)}")
        text_file = repo / fulltext_path(pid)
        if rep.check(text_file.exists(), where, f"full text not on disk; run fetch_paper.py {pid}"):
            found, qmsg = quote_in_text(r["quote"], text_file.read_text(encoding="utf-8"))
            good &= rep.check(found, where, f"quote: {qmsg}")
        else:
            good = False
        good &= rep.check(bool(r["location"].strip()), where, "empty location (page or section)")
        status[eid] = good
    return status


def check_run(rep: Report, repo: Path, run: Path, final: bool, evidence_ids: set[str]) -> set[str]:
    name = run.name
    for f in RUN_FILES:
        if final:
            rep.check((run / f).exists(), name, f"missing {f}")
    inp = run / "input.md"
    if inp.exists():
        rep.check(bool(SHA_RE.search(inp.read_text(encoding="utf-8"))), "input.md", "needs a line `- l-tack: <commit>` from harness_version.py")

    needs = sections(run / "needs.md", "N")
    need_keys = {n.key for n in needs}
    for n in needs:
        where = f"needs.md {n.key}"
        rep.check(n.get("Angle") in LENSES, where, f"Angle must be one of {', '.join(sorted(LENSES))}")
        rep.check(bool(n.get("Evidence")), where, "needs an Evidence line")

    cands = sections(run / "candidates.md", "C")
    judged = {s.key: s for s in sections(run / "checks.md", "C")}
    for c in cands:
        where = f"candidates.md {c.key}"
        rep.check(len(c.fields.get("Mechanism", [])) == 1, where, "exactly one Mechanism line: one claim, one mechanism")
        for f in ("Need", "Source", "Claim", "If it works", "Why it differs", "Strongest alternative", "Decisive test"):
            rep.check(bool(c.get(f)), where, f"needs a {f} line")
        if need_keys and c.get("Need"):
            rep.check(c.get("Need").split()[0] in need_keys or c.get("Need").startswith("human"), where, f"Need {c.get('Need')} is not a need in needs.md")
        if (run / "checks.md").exists():
            j = judged.get(c.key)
            if rep.check(j is not None, where, "no section in checks.md"):
                gen, judge = family(c.get("Source")), family(j.get("Judge"))
                if c.get("Source").startswith("human"):
                    rep.check(judge is not None, f"checks.md {c.key}", "Judge must name the judging model")
                else:
                    rep.check(gen is not None and judge is not None and gen != judge, f"checks.md {c.key}",
                              f"another vendor must judge: Source {c.get('Source')!r}, Judge {j.get('Judge')!r}")
        if final:
            rep.check(state_of(c.get("Status")) in STATES, where, f"Status must start with one of {', '.join(sorted(STATES))}")

    for b in sections(run / "baseline.md", "B"):
        rep.check(len(b.fields.get("Mechanism", [])) <= 1, f"baseline.md {b.key}", "at most one Mechanism line")

    blind = run / "blind-key.tsv"
    if blind.exists():
        _, rows = read_tsv(blind)
        rep.check([*rows[0].keys()] == BLIND_COLUMNS if rows else False, "blind-key.tsv", f"header must be {' | '.join(BLIND_COLUMNS)} with rows")
        blind_md = (run / "blind.md").read_text(encoding="utf-8") if (run / "blind.md").exists() else ""
        for r in rows:
            rep.check(f"Idea {r['label']}" in blind_md, "blind-key.tsv", f"label Idea {r['label']} is not in blind.md")
        leaks = sorted(set(re.findall(LEAK_RE, blind_md)))
        rep.check(not leaks, "blind.md", f"names a source or an item id, so it is not blind: {', '.join(leaks)}")

    check_header(rep, run / "decisions.tsv", DECISION_COLUMNS)
    refs: set[str] = set()
    for f in run.glob("*.md"):
        for ref in evidence_refs(f):
            refs.add(ref)
            rep.check(ref in evidence_ids, f"{f.name} [{ref}]", "no such row in evidence.tsv")
    return refs


def main() -> int:
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo")
    ap.add_argument("--run", help="run folder, such as runs/2026-12-10-continual")
    ap.add_argument("--final", action="store_true", help="the run must be complete")
    ap.add_argument("--offline", action="store_true", help="use only the citation cache")
    args = ap.parse_args()
    repo = repo_root(args.repo)
    rep = Report()

    evidence = check_header(rep, repo / "evidence.tsv", EVIDENCE_COLUMNS)
    for r in check_header(rep, repo / "feedback.tsv", FEEDBACK_COLUMNS):
        rep.check(r["verdict"] in FEEDBACK_VERDICTS, f"feedback.tsv {r['run']} {r['candidate']}", f"verdict must be {', '.join(sorted(FEEDBACK_VERDICTS))}")
    for r in check_header(rep, repo / "harness.tsv", HARNESS_COLUMNS):
        rep.check(r["verdict"] in HARNESS_VERDICTS, f"harness.tsv {r['ts']}", f"verdict must be {', '.join(sorted(HARNESS_VERDICTS))}")

    sums = repo / "eval" / "SHA256SUMS"
    if sums.exists():
        for line in sums.read_text(encoding="utf-8").splitlines():
            if line.strip():
                digest, name = line.split(maxsplit=1)
                f = repo / "eval" / name.strip().lstrip("*")
                rep.check(f.exists() and hashlib.sha256(f.read_bytes()).hexdigest() == digest, f"eval/{name.strip()}",
                          "changed or missing since the human froze eval/; only the human may change it")

    ids = {r["id"] for r in evidence}
    wanted = None
    if args.run:
        run = (repo / args.run).resolve()
        if not run.is_dir():
            print(f"[ERROR] no run folder {run}")
            return 2
        refs = check_run(rep, repo, run, args.final, ids)
        wanted = refs | {r["id"] for r in evidence if r["run"] == run.name}
    status = check_evidence(rep, repo, evidence, wanted, args.offline)

    for line in rep.bad:
        print(line)
    passed = sum(status.values())
    print(f"checks passed: {rep.ok}, failed: {len(rep.bad)}; evidence rows checked: {len(status)}, good: {passed}")
    return 1 if rep.bad else 0


if __name__ == "__main__":
    sys.exit(main())
