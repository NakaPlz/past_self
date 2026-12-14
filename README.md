# PastSelf

**Ask your past self anything.** PastSelf ingests a decade of your exported email, chats and notes, then answers questions that require remembering *all of it at once*: what you promised and never delivered, who you quietly lost touch with, how your opinion on something changed.

Built for the [Contextmaxxing Competition](https://subq.ai/contextmax) using **SubQ Savant** (`subq-savant-1.4`, 4M-token context) through the SubQ API.

---

## Why this needs long context

These questions are not keyword searches. Answering them requires holding every document of ten years in mind simultaneously and cross-referencing distant ones:

- *"I'll send it Friday"* in a 2016 email only means something when checked against a 2021 thread where the same person says *"still waiting"*.
- *"Who did I lose touch with?"* needs the full shape of every relationship: who was frequent in 2017, when the thread actually went quiet, whether anyone tried to revive it.
- *"How did my opinion on remote work change?"* needs the early takes, the reversals, and the jokes in between, in order.

A retrieval pipeline would fetch the wrong snippets: the promise and its follow-up rarely share vocabulary, and a lost contact is defined by the *absence* of documents, which similarity search cannot see. PastSelf instead sends the whole archive to Savant in **one request**, so the model reasons over the complete picture.

## How it uses SubQ Savant

| Where | What |
|---|---|
| `app/savant.py` | OpenAI-compatible client for `https://api.subq.ai/v1`, model `subq-savant-1.4`, with retry/backoff on 429/5xx |
| `app/corpus.py` | Serializes the normalized archive into one compact context (document headers with stable ids, dates, senders, subjects), estimates tokens, and packs within the 4M-token window using a time-stratified strategy so no year disappears |
| `app/queries.py` | Four one-shot long-context tasks: promise audit, lost contacts, opinion drift, free Q&A. The first three use Savant's **structured outputs** (`response_format: json_schema`) so results render as cards with evidence ids; free Q&A returns prose with `[DOC:<id>]` citations |

The whole archive goes into a single user message per question: Savant reads the entire corpus, reasons, and answers with citations that the UI resolves back to the original documents. A **Fast / Deep** toggle in the UI maps to Savant's `reasoning_effort` (`low` / `high`): fast for quick answers, deep for the full audit.

## Supported inputs

Drag & drop (or browse) in the archive panel, or copy files into `data/raw/` and press **Rescan**:

- Gmail Takeout or any mbox (`.mbox`)
- WhatsApp chat exports (`.txt`), 1:1 and groups, iOS and Android formats
- Telegram Desktop exports (`.json`)
- Markdown notes (`.md`) - Notion, Obsidian, plain folders
- Apple Notes / generic HTML notes (`.html`, `.htm`)
- Single email messages (`.eml`), plain text notes (`.txt`)
- A `.zip` containing any of the above (e.g. the raw Google Takeout archive)

Quoted reply chains and signatures are stripped during ingestion so threads stay signal-dense; duplicate exports are deduplicated at context time. The loaded files are listed in the UI, and **Reset** deletes the archive and the files from disk.

## Quickstart

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt

copy .env.example .env       # then add your SUBQ_API_KEY from https://console.subq.ai/api-keys

uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000, drop your exports in the archive panel (or put them in `data/raw/` and press **Rescan**), then ask.

### Try it without your own data

A fictional ten-year archive (2,500+ documents, ~145K context tokens) is included for demos:

```bash
python scripts/make_demo_data.py
```

then copy `samples/demo_archive/*` into `data/raw/` and scan. Everything in it is invented - persona, people, messages - so it is safe to show publicly.

### Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The suite (20 tests) covers the ingestion parsers (mbox, WhatsApp iOS/Android, Telegram, Markdown, HTML), corpus serialization, deduplication, time-stratified packing, the Savant query layer with a fake client, and the HTTP API including upload, zip-slip rejection and reset.

## Architecture

```
data/raw/  (mbox, txt, json, md, html)
   │
   ▼
app/ingest.py      parse → normalize → Doc(source, ts, author, recipients, title, text)
   │
   ▼
app/corpus.py      dedupe → compact serialization → token estimate → budget packing
   │
   ▼
app/queries.py     one Savant request per question (structured outputs or cited prose)
   │
   ▼
app/main.py        FastAPI + local UI (citations, cards, timeline)
```

## Languages

The interface ships in English and Spanish (switch in the header, remembered per browser). Savant answers in the interface language, or in the language of your question when you ask in another language. Names, verbatim quotes and dates always stay as they appear in the archive.

## Privacy

Your archive stays on your machine in `data/` (gitignored). The app only talks to the SubQ API when you ask a question, sending the archive context needed to answer it. SubQ deletes API inputs and outputs within 60 days by default, and zero data retention is available in the console. No telemetry, no other network calls.

## Context budgeting

Savant reads up to 4M tokens per request. PastSelf estimates tokens at ~3.3 chars/token (calibrated against Savant's tokenizer) and defaults to a 3.6M budget (headroom for instructions and the answer). If an archive exceeds the budget, documents are kept with an equal quota per year - notes and chats first, since they carry the most signal per token - so questions about 2016 still see 2016.

## Limitations

- Token counts are estimates (characters/4), not the model's tokenizer.
- The archive is re-read on every question: no cross-question cache yet (Savant's prompt caching would help with repeated asks).
- mbox files must contain text; attachments are ignored.
- Answers are only as good as the export: deleted emails are gone forever, which is also part of the story.

## License

MIT
