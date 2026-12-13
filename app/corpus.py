"""Turn the normalized document stream into one long-context payload for Savant."""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

from .config import CHARS_PER_TOKEN, CORPUS_PATH
from .models import Doc

SOURCE_PRIORITY = {"note": 0, "whatsapp": 1, "telegram": 1, "email": 2}


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // CHARS_PER_TOKEN)


def _short(value: str, limit: int) -> str:
    value = value.strip()
    return value if len(value) <= limit else value[: limit - 1] + "…"


def _date(doc: Doc) -> str:
    return doc.ts.strftime("%Y-%m-%d") if doc.ts else "unknown-date"


class Corpus:
    def __init__(self, docs: list[Doc], owner: Optional[str] = None):
        self.docs = sorted(docs, key=lambda d: d.ts or datetime.min)
        self.owner = owner or self._infer_owner()
        self.by_id = {d.id: d for d in self.docs}

    # -- persistence --------------------------------------------------------

    def save(self, path: Path = CORPUS_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            fh.write(json.dumps({"owner": self.owner}) + "\n")
            for doc in self.docs:
                fh.write(json.dumps(doc.to_dict(), ensure_ascii=False) + "\n")

    @classmethod
    def load(cls, path: Path = CORPUS_PATH) -> Optional["Corpus"]:
        if not path.exists():
            return None
        owner = None
        docs: list[Doc] = []
        with path.open("r", encoding="utf-8") as fh:
            for i, line in enumerate(fh):
                line = line.strip()
                if not line:
                    continue
                data = json.loads(line)
                if i == 0 and "owner" in data and "id" not in data:
                    owner = data["owner"]
                    continue
                docs.append(Doc.from_dict(data))
        return cls(docs, owner=owner) if docs else None

    # -- metadata -----------------------------------------------------------

    def _infer_owner(self) -> str:
        senders = Counter(d.author for d in self.docs if d.source == "email")
        if not senders:
            return "me"
        return senders.most_common(1)[0][0]

    def _is_owner(self, name: str) -> bool:
        if not name or not self.owner:
            return False
        n = name.lower().strip()
        o = self.owner.lower().strip()
        if o == n:
            return True
        m = re.search(r"<([^>]+)>", self.owner)
        if m and m.group(1).lower() in n:
            return True
        display = re.sub(r"<[^>]+>", "", self.owner).strip().lower()
        return bool(display) and (display == n or n == display.split()[0])

    def _who(self, name: str) -> str:
        if self._is_owner(name):
            return "me"
        display = re.sub(r"\s*<[^>]*>", "", name).strip()
        return _short(display or name, 60)

    def stats(self) -> dict:
        by_source = Counter(d.source for d in self.docs)
        by_year = Counter(d.ts.year for d in self.docs if d.ts)
        dates = [d.ts for d in self.docs if d.ts]
        return {
            "documents": len(self.docs),
            "owner": self.owner,
            "sources": dict(by_source),
            "years": dict(sorted(by_year.items())),
            "first": min(dates).strftime("%Y-%m-%d") if dates else None,
            "last": max(dates).strftime("%Y-%m-%d") if dates else None,
            "tokens": sum(estimate_tokens(d.text) for d in self.docs),
        }

    # -- serialization ------------------------------------------------------

    def _header_line(self, doc: Doc) -> str:
        src = {"whatsapp": "wa", "telegram": "tg"}.get(doc.source, doc.source)
        route = self._who(doc.author)
        if doc.recipients:
            route += " -> " + ", ".join(self._who(r) for r in doc.recipients[:3])
        meta = f"[DOC {doc.id} | {_date(doc)} | {src} | {route}"
        if doc.title:
            meta += f" | {_short(doc.title, 100)}"
        return meta + "]"

    def _serialize_doc(self, doc: Doc) -> str:
        return f"{self._header_line(doc)}\n{doc.text}\n"

    def context(
        self,
        budget_tokens: int,
        year_from: Optional[int] = None,
        year_to: Optional[int] = None,
        sources: Optional[list[str]] = None,
    ) -> "Context":
        docs = self.docs
        if year_from:
            docs = [d for d in docs if d.ts and d.ts.year >= year_from]
        if year_to:
            docs = [d for d in docs if d.ts and d.ts.year <= year_to]
        if sources:
            docs = [d for d in docs if d.source in sources]

        # Deduplicate true export duplicates (same message exported twice),
        # not repeated one-liners sent on different days.
        seen: set = set()
        unique: list[Doc] = []
        for doc in docs:
            key = (doc.source, doc.author, doc.ts, doc.text.strip()[:400])
            if key in seen:
                continue
            seen.add(key)
            unique.append(doc)

        serialized = {doc.id: self._serialize_doc(doc) for doc in unique}
        total_tokens = sum(estimate_tokens(s) for s in serialized.values())

        included = unique
        if total_tokens > budget_tokens:
            included = self._pack(unique, serialized, budget_tokens)

        included_ids = {d.id for d in included}
        kept = [d for d in unique if d.id in included_ids]
        tokens = sum(estimate_tokens(serialized[d.id]) for d in kept)

        by_source = Counter(d.source for d in kept)
        dates = [d.ts for d in kept if d.ts]
        body = "".join(serialized[d.id] for d in kept)
        header = (
            "=== PERSONAL ARCHIVE ===\n"
            f"Owner: {self.owner}\n"
            f"Span: {min(dates).strftime('%Y-%m-%d') if dates else '?'} -> "
            f"{max(dates).strftime('%Y-%m-%d') if dates else '?'}\n"
            f"Documents: {len(kept)} (" + ", ".join(f"{k} {v}" for k, v in by_source.most_common()) + ")\n"
            "Every document starts with a header line: "
            "[DOC id | date | source | from -> to | title]. "
            "Cite documents by id exactly as [DOC:<id>].\n"
            "=== DOCUMENTS ===\n"
        )
        text = header + body
        return Context(
            text=text,
            included=len(kept),
            dropped=len(unique) - len(kept),
            tokens=tokens,
            budget=budget_tokens,
        )

    def _pack(self, docs: list[Doc], serialized: dict[str, str], budget: int) -> list[Doc]:
        """Keep the whole time span: give every year an equal quota, and inside a
        year prefer notes and chats (high signal per token) over email."""
        by_year: dict[int, list[Doc]] = {}
        for doc in docs:
            by_year.setdefault(doc.ts.year if doc.ts else 0, []).append(doc)

        quota = budget // max(1, len(by_year))
        kept: list[Doc] = []
        leftovers: list[Doc] = []
        spent = 0
        for year in sorted(by_year):
            year_docs = sorted(
                by_year[year], key=lambda d: (SOURCE_PRIORITY.get(d.source, 3), -d.ts.timestamp() if d.ts else 0)
            )
            year_spent = 0
            for doc in year_docs:
                cost = estimate_tokens(serialized[doc.id])
                if year_spent + cost <= quota:
                    kept.append(doc)
                    year_spent += cost
                    spent += cost
                else:
                    leftovers.append(doc)
        remaining = budget - spent
        for doc in sorted(leftovers, key=lambda d: (SOURCE_PRIORITY.get(d.source, 3), -(d.ts.timestamp() if d.ts else 0))):
            cost = estimate_tokens(serialized[doc.id])
            if cost <= remaining:
                kept.append(doc)
                remaining -= cost
        return sorted(kept, key=lambda d: d.ts or datetime.min)

    def snippet(self, doc_id: str, chars: int = 420) -> Optional[dict]:
        doc = self.by_id.get(doc_id)
        if not doc:
            return None
        return {
            "id": doc.id,
            "date": _date(doc),
            "source": doc.source,
            "author": doc.author,
            "title": doc.title,
            "text": doc.text[:chars] + ("…" if len(doc.text) > chars else ""),
        }


@dataclass
class Context:
    text: str
    included: int
    dropped: int
    tokens: int
    budget: int
