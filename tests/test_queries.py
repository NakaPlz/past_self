import json
from datetime import datetime

import pytest

from app.corpus import Corpus
from app.models import Doc, make_doc_id
from app.queries import ask


class FakeSavant:
    def __init__(self, reply):
        self.reply = reply
        self.calls = []
        self.last_usage = {}

    def complete(self, system, user, max_tokens=16000, schema=None, reasoning_effort=None):
        self.calls.append(
            {"system": system, "user": user, "schema": schema, "reasoning_effort": reasoning_effort}
        )
        return self.reply


def build_corpus():
    ts = datetime(2016, 2, 3)
    text = "I'll send you the portfolio by Friday."
    doc = Doc(
        id=make_doc_id("email", ts, "Alex <a@x.com>", text),
        ts=ts,
        source="email",
        author="Alex <a@x.com>",
        recipients=["Priya <p@x.com>"],
        title="portfolio",
        text=text,
    )
    return Corpus([doc])


def test_promises_citations_lang_and_reasoning():
    corpus = build_corpus()
    doc_id = corpus.docs[0].id
    reply = json.dumps(
        {
            "promises": [
                {
                    "promise": "portfolio",
                    "made_to": "Priya",
                    "date_made": "2016-02-03",
                    "status": "broken",
                    "why": "never sent",
                    "evidence": [doc_id],
                }
            ]
        }
    )
    fake = FakeSavant(reply)
    answer = ask(corpus, "promises", savant=fake, lang="es", reasoning_effort="low")

    assert answer.data["promises"][0]["status"] == "broken"
    assert doc_id in answer.citations
    assert "Spanish" in fake.calls[0]["system"]
    assert fake.calls[0]["reasoning_effort"] == "low"
    assert fake.calls[0]["schema"] is not None


def test_chat_citation_extraction():
    corpus = build_corpus()
    doc_id = corpus.docs[0].id
    fake = FakeSavant(f"You promised it here [DOC:{doc_id}].")
    answer = ask(corpus, "chat", savant=fake, question="What did I promise?")
    assert doc_id in answer.citations
    assert fake.calls[0]["schema"] is None


def test_drift_requires_topic():
    corpus = build_corpus()
    with pytest.raises(ValueError):
        ask(corpus, "drift", savant=FakeSavant("{}"))


def test_unknown_mode_rejected():
    corpus = build_corpus()
    with pytest.raises(ValueError):
        ask(corpus, "vibes", savant=FakeSavant("{}"))
