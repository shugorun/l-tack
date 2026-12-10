"""The shape of a research repository's records, shared by check_records.py and metrics.py.

The formats here are the contract between the research skill, the improvement
skill and the scripts. Change them only together with every reader.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

EVIDENCE_COLUMNS = ["id", "run", "claim", "paper", "title", "fulltext", "quote", "location"]
FEEDBACK_COLUMNS = ["ts", "run", "candidate", "verdict", "reason"]
FEEDBACK_VERDICTS = {"advance", "hold", "drop"}
HARNESS_COLUMNS = ["ts", "failure", "change", "before", "after", "metrics", "verdict", "note"]
HARNESS_VERDICTS = {"proposed", "adopted", "rejected", "hold"}
DECISION_COLUMNS = ["ts", "phase", "decision", "why", "evidence", "result"]
BLIND_COLUMNS = ["label", "source", "item"]

RUN_FILES = ["input.md", "needs.md", "prior-art.md", "candidates.md", "checks.md", "baseline.md", "blind.md", "packet.md", "decisions.tsv", "blind-key.tsv"]
LENSES = {"compromise", "given up", "waste", "goal-metric mismatch", "fixed assumption", "new capability", "other"}
STATES = {"continue", "hold", "reject"}
FAMILIES = {"claude": "Claude", "opus": "Claude", "fable": "Claude", "sonnet": "Claude", "haiku": "Claude", "codex": "Codex", "gpt": "Codex"}

# Records are written in the human's language, so a full-width colon (U+FF1A) also separates a key from its value.
COLON = "[:" + chr(0xFF1A) + "]"
SECTION_RE = re.compile(rf"^##\s+([A-Z]\d+)\s*{COLON}?\s*(.*)$")
FIELD_RE = re.compile(rf"^\s*-\s*([A-Za-z][A-Za-z -]{{0,39}}?)\s*{COLON}\s*(.*)$")
EVIDENCE_REF_RE = re.compile(r"\[(E\d+)\]")
SHA_RE = re.compile(rf"^\s*-\s*l-tack\s*{COLON}\s*([0-9a-f]{{7,40}}(-dirty)?)\s*$", re.M)


@dataclass
class Section:
    key: str
    title: str
    fields: dict[str, list[str]] = field(default_factory=dict)

    def get(self, name: str) -> str:
        values = self.fields.get(name) or [""]
        return values[0]


def sections(path: Path, prefix: str) -> list[Section]:
    """`## C1: title` headings and the `- Name: value` lines under each."""
    out: list[Section] = []
    if not path.exists():
        return out
    current: Section | None = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = SECTION_RE.match(line)
        if m:
            current = Section(m.group(1), m.group(2).strip()) if m.group(1).startswith(prefix) else None
            if current:
                out.append(current)
            continue
        if line.startswith("## "):
            current = None
            continue
        f = FIELD_RE.match(line)
        if current and f:
            current.fields.setdefault(f.group(1), []).append(f.group(2).strip())
    return out


def family(model: str) -> str | None:
    low = model.lower()
    for key, fam in FAMILIES.items():
        if key in low:
            return fam
    return None


def state_of(value: str) -> str:
    head = re.split(rf"\s*[—\-–]\s*|\s*{COLON}\s*", value.strip(), maxsplit=1)[0]
    return head.strip()


def evidence_refs(path: Path) -> set[str]:
    return set(EVIDENCE_REF_RE.findall(path.read_text(encoding="utf-8"))) if path.exists() else set()
