#!/usr/bin/env python3
"""Search Semantic Scholar, or walk a paper's citation graph.

A shallow keyword search misses known work. Search the same idea in several
phrasings, then walk citations both ways from the closest hits.

  python scripts/s2.py search "parameter efficient continual learning" --run runs/<dir>
  python scripts/s2.py graph arXiv:2404.10844 --direction both
Set S2_API_KEY to raise the rate limit.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import urllib.parse
import xml.etree.ElementTree as ET

from litlib import ARXIV_API, ATOM, http_get, parse_id, repo_root, s2_get, utf8_stdio

FIELDS = "title,year,externalIds,citationCount,venue"


def best_id(p: dict) -> str:
    ext = p.get("externalIds") or {}
    for key, prefix in (("ArXiv", "arXiv"), ("ACL", "ACL"), ("DOI", "DOI")):
        if ext.get(key):
            return f"{prefix}:{ext[key]}"
    return f"S2:{p.get('paperId') or '-'}"


def show(papers: list[dict], top: int) -> None:
    for p in papers[:top]:
        cited = p.get("citationCount")
        print(f"  {p.get('year') or '----'}  cited {'-' if cited is None else cited:>6}  {best_id(p):<32}  {p.get('title')}")


STOPWORDS = {"a", "an", "the", "of", "in", "on", "for", "to", "and", "or", "with", "by", "via", "from", "is", "are"}


def arxiv_query(query: str) -> str:
    """Every word or quoted phrase must appear in the title or abstract. arXiv ORs bare words otherwise."""
    terms = re.findall(r'"[^"]+"|\S+', query)
    terms = [t for t in terms if t.strip('"').lower() not in STOPWORDS]
    return " AND ".join(f"(ti:{t} OR abs:{t})" for t in terms)


def arxiv_search(query: str, limit: int) -> list[dict]:
    url = ARXIV_API + "?" + urllib.parse.urlencode({"search_query": arxiv_query(query), "max_results": limit, "sortBy": "relevance"})
    papers = []
    for entry in ET.fromstring(http_get(url)).findall(f"{ATOM}entry"):
        m = re.search(r"arxiv\.org/abs/(.+?)(v\d+)?$", entry.findtext(f"{ATOM}id") or "")
        if m:
            papers.append({
                "title": " ".join((entry.findtext(f"{ATOM}title") or "").split()),
                "year": (entry.findtext(f"{ATOM}published") or "")[:4],
                "externalIds": {"ArXiv": m.group(1)},
            })
    return papers


def cmd_search(args) -> int:
    params = {"query": args.query, "fields": FIELDS, "limit": args.limit}
    if args.year:
        params["year"] = args.year
    source = "Semantic Scholar"
    try:
        papers = s2_get("paper/search", params).get("data") or []
    except Exception as e:  # noqa: BLE001
        print(f"[WARN] Semantic Scholar search failed ({e}). Falling back to arXiv search, which has no citation counts. Set S2_API_KEY to avoid the rate limit.")
        source = "arXiv"
        try:
            papers = arxiv_search(args.query, args.limit)
        except Exception as e2:  # noqa: BLE001
            print(f"[ERROR] arXiv search failed too: {e2}")
            return 2
    print(f"== {len(papers)} results from {source} for: {args.query}")
    show(papers, args.limit)
    if args.run:
        log = repo_root(args.repo) / args.run / "searches.tsv"
        new = not log.exists()
        with log.open("a", encoding="utf-8") as f:
            if new:
                f.write("ts\tquery\tresults\n")
            f.write(f"{dt.datetime.now().isoformat(timespec='seconds')}\t{' '.join(args.query.split())}\t{len(papers)} ({source})\n")
    return 0


def cmd_graph(args) -> int:
    repo = repo_root(args.repo)
    pid = parse_id(args.paper)
    out_dir = repo / "literature" / "graph"
    out_dir.mkdir(parents=True, exist_ok=True)
    for d in (["citations", "references"] if args.direction == "both" else [args.direction]):
        try:
            payload = s2_get(f"paper/{urllib.parse.quote(str(pid), safe=':/')}/{d}", {"fields": FIELDS, "limit": min(args.limit, 1000)})
        except Exception as e:  # noqa: BLE001
            print(f"[ERROR] could not fetch {d}: {e}")
            continue
        key = "citingPaper" if d == "citations" else "citedPaper"
        papers = sorted((x.get(key) or {} for x in payload.get("data") or []), key=lambda p: p.get("citationCount") or 0, reverse=True)
        out = out_dir / f"{pid.safe}-{d}.json"
        out.write_text(json.dumps(papers, ensure_ascii=False, indent=1), encoding="utf-8")
        label = "papers citing it" if d == "citations" else "papers it cites"
        print(f"== {label}: {len(papers)} (saved to literature/graph/{out.name})")
        show(papers, args.top)
    return 0


def main() -> int:
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=20)
    s.add_argument("--year", help="such as 2022- or 2020-2024")
    s.add_argument("--run", help="run folder; the query is logged to <run>/searches.tsv")
    g = sub.add_parser("graph")
    g.add_argument("paper")
    g.add_argument("--direction", choices=["citations", "references", "both"], default="both")
    g.add_argument("--limit", type=int, default=200)
    g.add_argument("--top", type=int, default=30)
    args = ap.parse_args()
    return cmd_search(args) if args.cmd == "search" else cmd_graph(args)


if __name__ == "__main__":
    sys.exit(main())
