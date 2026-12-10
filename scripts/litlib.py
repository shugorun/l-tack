"""Shared helpers for l-tack's literature and record scripts.

Paper ids use Semantic Scholar's prefixes: `arXiv:2404.10844`, `ACL:2023.acl-long.1`,
`DOI:10.18653/v1/2023.acl-long.1`. A bare arXiv id is read as `arXiv:`.
Every path is relative to the research repository, which is `--repo`, then
`$LTACK_RESEARCH_REPO`, then the current directory.
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

UA = "l-tack/0.1 (research literature tools)"
S2_API = "https://api.semanticscholar.org/graph/v1"
ARXIV_API = "https://export.arxiv.org/api/query"
ATOM = "{http://www.w3.org/2005/Atom}"
TITLE_MATCH_MIN = 0.8

ARXIV_RE = re.compile(r"^(\d{4}\.\d{4,5}|[a-z\-]+(\.[A-Z]{2})?/\d{7})(v\d+)?$")
ACL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.\-]*$")
DOI_RE = re.compile(r"^10\.\d{4,9}/\S+$")
KINDS = {"arxiv": "arXiv", "acl": "ACL", "doi": "DOI"}


def utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")


def repo_root(arg: str | None) -> Path:
    return Path(arg or os.environ.get("LTACK_RESEARCH_REPO") or os.getcwd()).resolve()


@dataclass(frozen=True)
class PaperId:
    kind: str
    value: str

    def __str__(self) -> str:
        return f"{self.kind}:{self.value}"

    @property
    def safe(self) -> str:
        return re.sub(r"[^A-Za-z0-9.\-]", "_", f"{self.kind}_{self.value}")


def parse_id(text: str) -> PaperId:
    raw = text.strip()
    kind, sep, value = raw.partition(":")
    if not sep:
        kind, value = "arxiv", raw
    kind = KINDS.get(kind.lower())
    value = value.strip()
    if kind == "arXiv" and ARXIV_RE.match(value):
        return PaperId(kind, re.sub(r"v\d+$", "", value))
    if kind == "ACL" and ACL_RE.match(value):
        return PaperId(kind, value)
    if kind == "DOI" and DOI_RE.match(value):
        return PaperId(kind, value.lower())
    raise ValueError(f"not a paper id: {text!r} (use arXiv:<id>, ACL:<id> or DOI:<doi>)")


def fulltext_path(pid: PaperId) -> str:
    return f"literature/papers/{pid.safe}.txt"


def http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 60, tries: int = 5) -> bytes:
    hdrs = {"User-Agent": UA, **(headers or {})}
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdrs), timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                time.sleep(4 * (attempt + 1))
                continue
            raise
        except urllib.error.URLError:
            if attempt < tries - 1:
                time.sleep(4 * (attempt + 1))
                continue
            raise
    raise RuntimeError("unreachable")


def s2_headers() -> dict[str, str]:
    key = os.environ.get("S2_API_KEY")
    return {"x-api-key": key} if key else {}


def s2_get(path: str, params: dict[str, str | int]) -> dict:
    url = f"{S2_API}/{path}?{urllib.parse.urlencode(params)}"
    return json.loads(http_get(url, s2_headers()))


def lookup_title(pid: PaperId) -> str | None:
    """The title the source of record gives for this id, or None when the id does not exist."""
    if pid.kind == "arXiv":
        url = ARXIV_API + "?" + urllib.parse.urlencode({"id_list": pid.value, "max_results": 1})
        root = ET.fromstring(http_get(url))
        for entry in root.findall(f"{ATOM}entry"):
            title = " ".join((entry.findtext(f"{ATOM}title") or "").split())
            if re.search(r"arxiv\.org/abs/", entry.findtext(f"{ATOM}id") or "") and title and title.lower() != "error":
                return title
        return None
    try:
        data = s2_get(f"paper/{urllib.parse.quote(str(pid), safe=':/')}", {"fields": "title"})
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return data.get("title") or None


def norm_title(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKC", t or "").lower()).strip()


def title_ratio(a: str, b: str) -> float:
    return difflib.SequenceMatcher(None, norm_title(a), norm_title(b)).ratio()


def load_cache(repo: Path) -> dict:
    p = repo / "literature" / "citations.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def save_cache(repo: Path, cache: dict) -> None:
    p = repo / "literature" / "citations.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    tmp.replace(p)


def verify_citation(repo: Path, cache: dict, pid: PaperId, title: str, offline: bool = False) -> tuple[bool, str]:
    """Check that the id exists and that its real title matches `title`. Caches only what the API returned."""
    key = str(pid)
    if key not in cache:
        if offline:
            return False, "not in the citation cache (run without --offline)"
        cache[key] = {"title": lookup_title(pid), "checked_at": dt.datetime.now().isoformat(timespec="seconds")}
        save_cache(repo, cache)
        if pid.kind == "arXiv":
            time.sleep(3)
    found = cache[key]["title"]
    if not found:
        return False, "does not exist"
    if not title.strip():
        return False, f"no title to compare (real title: {found})"
    ratio = title_ratio(title, found)
    if ratio < TITLE_MATCH_MIN:
        return False, f"title mismatch {ratio:.2f}: recorded {title!r}, real {found!r}"
    return True, found


def norm_quote(s: str) -> str:
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", s).lower())


QUOTE_MIN = 40
SEGMENT_MIN = 15


def quote_in_text(quote: str, text: str) -> tuple[bool, str]:
    """The quote, split at `...`, must appear in order in the text, compared on letters and digits only."""
    segments = [norm_quote(s) for s in re.split(r"\.\.\.|…", quote)]
    segments = [s for s in segments if s]
    total = sum(len(s) for s in segments)
    if total < QUOTE_MIN:
        return False, f"quote too short ({total} letters, need {QUOTE_MIN})"
    if any(len(s) < SEGMENT_MIN for s in segments):
        return False, f"a quote segment is shorter than {SEGMENT_MIN} letters"
    body = norm_quote(text)
    pos = 0
    for s in segments:
        i = body.find(s, pos)
        if i < 0:
            return False, f"not in the full text: {s[:60]}..."
        pos = i + len(s)
    return True, "found"


def read_tsv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines:
        return [], []
    header = lines[0].split("\t")
    rows = []
    for line in lines[1:]:
        if line.strip():
            cells = line.split("\t")
            rows.append(dict(zip(header, cells + [""] * (len(header) - len(cells)))))
    return header, rows
