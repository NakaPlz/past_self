from datetime import datetime

from app.corpus import Corpus
from app.models import Doc, make_doc_id


def make(source="email", author="Ana <ana@x.com>", text="hello", ts=None, title="", recipients=()):
    ts = ts or datetime(2016, 3, 4, 10, 0)
    return Doc(
        id=make_doc_id(source, ts, author, text),
        ts=ts,
        source=source,
        author=author,
        recipients=list(recipients),
        title=title,
        text=text,
    )


def test_owner_inference_and_who():
    corpus = Corpus([
        make(author="Ana <ana@x.com>", text="one"),
        make(author="Ana <ana@x.com>", text="two"),
        make(author="Beto <b@x.com>", text="three"),
    ])
    assert corpus.owner == "Ana <ana@x.com>"
    assert corpus._who("Ana <ana@x.com>") == "me"
    assert corpus._who("Ana") == "me"
    assert corpus._who("Beto <b@x.com>") == "Beto"


def test_serialization_header():
    corpus = Corpus([make(author="Ana <ana@x.com>", recipients=["Beto <b@x.com>"], title="Re: trip")])
    doc = corpus.docs[0]
    header = corpus._header_line(doc)
    assert header.startswith(f"[DOC {doc.id} | 2016-03-04 | email | me -> Beto")
    assert "Re: trip" in header


def test_dedupe_same_message_only():
    ts = datetime(2016, 3, 4, 10, 0)
    same = make(text="duplicate", ts=ts)
    later = make(text="duplicate", ts=datetime(2017, 3, 4, 10, 0))
    corpus = Corpus([same, same, later])
    ctx = corpus.context(budget_tokens=100_000)
    assert ctx.included == 2  # identical message collapsed, repeated line on another day kept


def test_time_stratified_packing():
    docs = []
    for year in (2014, 2015, 2016):
        for i in range(5):
            docs.append(make(text=f"{year} document {i} " + "word " * 40, ts=datetime(year, 6, 1, i)))
    corpus = Corpus(docs)
    ctx = corpus.context(budget_tokens=400)
    assert ctx.dropped > 0
    packed_years = {d.ts.year for d in corpus.docs if d.id in ctx.text}
    assert {2014, 2015, 2016} <= packed_years


def test_save_and_load_roundtrip(tmp_path):
    corpus = Corpus([make(text="persist me"), make(source="note", author="me", text="and me")])
    path = tmp_path / "corpus.jsonl"
    corpus.save(path)
    loaded = Corpus.load(path)
    assert loaded is not None
    assert loaded.owner == corpus.owner
    assert [d.id for d in loaded.docs] == [d.id for d in corpus.docs]


def test_snippet_resolution():
    doc = make(text="a promise lives here " * 30)
    corpus = Corpus([doc])
    snippet = corpus.snippet(doc.id, chars=50)
    assert snippet["id"] == doc.id
    assert len(snippet["text"]) <= 51
    assert corpus.snippet("deadbeef") is None
