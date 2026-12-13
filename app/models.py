from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Doc:
    """One message, email or note from the personal archive."""

    id: str
    ts: Optional[datetime]
    source: str  # email | whatsapp | telegram | note
    author: str
    recipients: list[str] = field(default_factory=list)
    title: str = ""
    text: str = ""
    origin: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d["ts"] = self.ts.isoformat() if self.ts else None
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Doc":
        d = dict(d)
        ts = d.get("ts")
        d["ts"] = datetime.fromisoformat(ts) if ts else None
        return cls(**d)


def make_doc_id(source: str, ts: Optional[datetime], author: str, text: str) -> str:
    """Stable id so citations survive re-ingestion."""
    h = hashlib.sha1()
    h.update(source.encode("utf-8", "ignore"))
    h.update((ts.isoformat() if ts else "").encode())
    h.update(author.encode("utf-8", "ignore"))
    h.update(text[:300].encode("utf-8", "ignore"))
    return h.hexdigest()[:8]
