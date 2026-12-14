"""The questions PastSelf asks of the whole archive, in one Savant request each."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Optional

from .corpus import Corpus, Context
from .savant import Savant

CITATION_RE = re.compile(r"\[DOC:([0-9a-f]{6,12})\]")

LANGUAGE_NAMES = {
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "pt": "Portuguese",
}


def system_prompt(lang: str = "en") -> str:
    language = LANGUAGE_NAMES.get(lang, "English")
    return (
        "You are PastSelf, an analyst with perfect memory of one person's personal archive: "
        "their emails, chats and notes across many years. You read the entire archive before answering.\n"
        "Rules:\n"
        "- Base every claim on documents in the archive. Cite supporting documents by id exactly as [DOC:<id>].\n"
        "- Keep names, dates and quotes exact. When evidence conflicts, trust the most recent document and say so.\n"
        "- If the archive does not contain the answer, say so plainly instead of guessing.\n"
        f"- Answer language: {language}. This is the language of the person using PastSelf, and the English "
        "task instructions do not change it. Only switch language if the person's own question "
        "(not our instructions) is clearly written in another language. "
        "Keep names, verbatim quotes and dates exactly as they appear in the archive.\n"
        "- Never invent documents or ids."
    )

USER_CONTENT = "{corpus}\n=== QUESTION ===\n{question}"

# ---------------------------------------------------------------------------
# schemas
# ---------------------------------------------------------------------------

PROMISES_SCHEMA = {
    "name": "promise_audit",
    "schema": {
        "type": "object",
        "properties": {
            "promises": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "promise": {"type": "string", "description": "What the owner committed to, in one sentence."},
                        "made_to": {"type": "string"},
                        "date_made": {"type": "string", "description": "ISO date YYYY-MM-DD"},
                        "status": {"type": "string", "enum": ["kept", "broken", "unclear", "recurring"]},
                        "why": {"type": "string", "description": "1-2 sentences with dates explaining the status."},
                        "evidence": {"type": "array", "items": {"type": "string"}, "description": "Document ids."},
                    },
                    "required": ["promise", "made_to", "date_made", "status", "why", "evidence"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["promises"],
        "additionalProperties": False,
    },
}

CONTACTS_SCHEMA = {
    "name": "lost_contacts",
    "schema": {
        "type": "object",
        "properties": {
            "people": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "relationship": {"type": "string"},
                        "last_contact": {"type": "string", "description": "ISO date YYYY-MM-DD"},
                        "peak_period": {"type": "string", "description": "e.g. 2016-2018"},
                        "why_faded": {"type": "string", "description": "What the archive shows, 1-2 sentences."},
                        "evidence": {"type": "array", "items": {"type": "string"}, "description": "Document ids."},
                    },
                    "required": ["name", "relationship", "last_contact", "peak_period", "why_faded", "evidence"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["people"],
        "additionalProperties": False,
    },
}

DRIFT_SCHEMA = {
    "name": "opinion_drift",
    "schema": {
        "type": "object",
        "properties": {
            "topic": {"type": "string"},
            "timeline": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "period": {"type": "string", "description": "e.g. 2017 or 2021-03"},
                        "stance": {"type": "string", "description": "Short label, e.g. 'skeptical'."},
                        "summary": {"type": "string"},
                        "quote": {"type": "string", "description": "Short verbatim quote from the archive."},
                        "evidence": {"type": "array", "items": {"type": "string"}, "description": "Document ids."},
                    },
                    "required": ["period", "stance", "summary", "quote", "evidence"],
                    "additionalProperties": False,
                },
            },
            "current": {"type": "string", "description": "The owner's latest stance."},
            "changed_because": {"type": "string", "description": "What the archive shows drove the change."},
        },
        "required": ["topic", "timeline", "current", "changed_because"],
        "additionalProperties": False,
    },
}

# ---------------------------------------------------------------------------
# prompts
# ---------------------------------------------------------------------------

PROMPTS = {
    "promises": (
        "Audit the promises the owner made. Find explicit commitments in the archive "
        "(\"I'll send...\", \"te mando\", \"promise\", \"I'll pay you back\", \"let's do it next week\", "
        "deadlines they accepted, \"I owe you\"). Then look for later documents showing what happened.\n"
        "Return up to 30 promises, most important first, keeping mostly broken, recurring or unclear ones. "
        "status: kept = evidence it happened; broken = the archive shows it never happened or was abandoned; "
        "unclear = no follow-up either way; recurring = the same promise repeated over time. "
        "evidence: the document ids of the promise and, when relevant, the follow-up."
    ),
    "contacts": (
        "Find the people the owner lost contact with. A real loss means the relationship mattered at some point "
        "(frequent, warm or long-running exchange) and then simply faded: no falling-out required, no one-off "
        "transactions, no mailing lists or automated senders.\n"
        "For each person give the last document exchanged with them (ISO date), their peak period, and what the "
        "archive shows about why it faded. Up to 15 people, the ones most missed first. evidence: document ids "
        "from both the peak and the last exchange when available."
    ),
    "drift": (
        "Trace how the owner's opinion about \"{topic}\" changed over the years. Walk through every mention "
        "chronologically: early takes, reversals, jokes, decisions.\n"
        "timeline: one entry per distinct stance period (not per document), oldest first. stance is a 1-3 word label. "
        "quote must be verbatim from the archive. current: the latest stance. changed_because: what the archive shows "
        "drove the change, or 'no clear cause in the archive'. evidence: document ids for each entry."
    ),
    "chat": "{question}",
}


@dataclass
class Answer:
    mode: str
    text: str
    data: Optional[dict] = None
    citations: dict = field(default_factory=dict)
    context: dict = field(default_factory=dict)
    usage: dict = field(default_factory=dict)


def _collect_citations(corpus: Corpus, text: str, data: Optional[dict]) -> dict:
    ids = set(CITATION_RE.findall(text or ""))
    if data:
        def walk(node):
            if isinstance(node, dict):
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)
            elif isinstance(node, str) and re.fullmatch(r"[0-9a-f]{6,12}", node):
                ids.add(node)
        walk(data)
    out = {}
    for doc_id in ids:
        snippet = corpus.snippet(doc_id)
        if snippet:
            out[doc_id] = snippet
    return out


def ask(
    corpus: Corpus,
    mode: str,
    *,
    savant: Optional[Savant] = None,
    topic: str = "",
    question: str = "",
    year_from: Optional[int] = None,
    year_to: Optional[int] = None,
    sources: Optional[list[str]] = None,
    budget_tokens: int = 3_600_000,
    lang: str = "en",
    reasoning_effort: Optional[str] = None,
) -> Answer:
    if mode not in ("promises", "contacts", "drift", "chat"):
        raise ValueError(f"Unknown mode: {mode}")
    if mode == "drift" and not topic.strip():
        raise ValueError("The drift mode needs a topic.")
    if mode == "chat" and not question.strip():
        raise ValueError("The chat mode needs a question.")

    savant = savant or Savant()
    ctx: Context = corpus.context(
        budget_tokens=budget_tokens,
        year_from=year_from,
        year_to=year_to,
        sources=sources,
    )
    prompt = PROMPTS[mode].format(topic=topic, question=question)
    user = USER_CONTENT.format(corpus=ctx.text, question=prompt)

    schema = {"promises": PROMISES_SCHEMA, "contacts": CONTACTS_SCHEMA, "drift": DRIFT_SCHEMA}.get(mode)
    max_tokens = 16_000 if mode == "chat" else 32_000
    raw = savant.complete(
        system_prompt(lang),
        user,
        max_tokens=max_tokens,
        schema=schema,
        reasoning_effort=reasoning_effort,
    )

    data = None
    text = raw
    if schema:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            data = None

    citations = _collect_citations(corpus, raw, data)
    context_info = {
        "documents_used": ctx.included,
        "documents_dropped": ctx.dropped,
        "tokens": ctx.tokens,
        "budget": ctx.budget,
    }
    return Answer(mode=mode, text=text, data=data, citations=citations,
                  context=context_info, usage=savant.last_usage)
