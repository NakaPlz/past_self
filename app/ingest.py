"""Ingest personal archive exports into a single normalized document stream.

Supported formats (all parsed with the standard library):
  - Gmail Takeout / generic mbox  (.mbox)
  - WhatsApp chat export         (.txt)
  - Telegram Desktop export      (.json with a "messages" list)
  - Markdown notes               (.md, Notion / Obsidian exports)
  - Apple Notes / generic HTML   (.html, .htm)
  - Single email messages        (.eml)
  - Plain text notes             (.txt without a chat pattern)
"""

from __future__ import annotations

import json
import mailbox
import re
from datetime import datetime
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from html import unescape
from pathlib import Path
from typing import Iterable, Optional

from .models import Doc, make_doc_id

MAX_DOC_CHARS = 40_000

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

_QUOTE_HEADER = re.compile(
    r"^\s*(On .{0,300}wrote:|El .{0,300}escribi[oó]:|Em .{0,300}escreveu:"
    r"|Le .{0,300}a [eé]crit:|Am .{0,300}schrieb .{0,300}:)\s*$",
    re.IGNORECASE,
)
_QUOTE_DIVIDER = re.compile(
    r"^\s*(-{2,}\s*Original Message\s*-{2,}|_{10,}|From: .+Sent: .+)$",
    re.IGNORECASE,
)


def html_to_text(html: str) -> str:
    html = re.sub(r"(?is)<(script|style|head).*?</\1>", " ", html)
    html = re.sub(r"(?i)<br\s*/?>", "\n", html)
    html = re.sub(r"(?i)</(p|div|li|tr|h[1-6]|blockquote|td)>", "\n", html)
    html = re.sub(r"(?i)<li[^>]*>", "• ", html)
    html = re.sub(r"<[^>]+>", " ", html)
    text = unescape(html)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def strip_quoted_reply(text: str) -> str:
    """Drop quoted history and signatures so long threads stay signal-dense."""
    lines = text.splitlines()
    kept: list[str] = []
    for line in lines:
        if _QUOTE_HEADER.match(line) or _QUOTE_DIVIDER.match(line):
            break
        if line.lstrip().startswith(">"):
            continue
        kept.append(line)
    text = "\n".join(kept)

    # RFC signature marker near the end.
    sig = text.rfind("\n-- \n")
    if sig > len(text) * 0.6:
        text = text[:sig]

    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def read_text(path: Path) -> str:
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        try:
            return path.read_text(encoding=enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return path.read_text(encoding="utf-8", errors="ignore")


def _doc(source: str, ts: Optional[datetime], author: str, text: str,
         title: str = "", recipients: Optional[list[str]] = None,
         origin: str = "") -> Optional[Doc]:
    text = text.strip()
    if len(text) < 2:
        return None
    text = text[:MAX_DOC_CHARS]
    return Doc(
        id=make_doc_id(source, ts, author, text),
        ts=ts,
        source=source,
        author=author.strip() or "unknown",
        recipients=recipients or [],
        title=title.strip()[:300],
        text=text,
        origin=origin,
    )


# ---------------------------------------------------------------------------
# mbox / email
# ---------------------------------------------------------------------------


def _email_body(msg) -> str:
    plain: list[str] = []
    html: list[str] = []
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            if part.get_content_disposition() == "attachment":
                continue
            if ctype == "text/plain":
                try:
                    plain.append(part.get_content())
                except Exception:
                    payload = part.get_payload(decode=True) or b""
                    plain.append(payload.decode(part.get_content_charset() or "utf-8", "ignore"))
            elif ctype == "text/html":
                try:
                    html.append(part.get_content())
                except Exception:
                    payload = part.get_payload(decode=True) or b""
                    html.append(payload.decode(part.get_content_charset() or "utf-8", "ignore"))
    else:
        ctype = msg.get_content_type()
        try:
            body = msg.get_content()
        except Exception:
            payload = msg.get_payload(decode=True) or b""
            body = payload.decode(msg.get_content_charset() or "utf-8", "ignore")
        if ctype == "text/html":
            html.append(body)
        else:
            plain.append(body)
    text = "\n".join(plain) if plain else "\n".join(html_to_text(h) for h in html)
    return strip_quoted_reply(text)


def _email_doc(msg, origin: str, source: str = "email") -> Optional[Doc]:
    try:
        date = parsedate_to_datetime(msg.get("Date")) if msg.get("Date") else None
    except (TypeError, ValueError):
        date = None
    if date and date.tzinfo:
        date = date.astimezone().replace(tzinfo=None)
    sender = str(msg.get("From", "unknown"))
    recipients = [r.strip() for r in str(msg.get("To", "")).split(",") if r.strip()]
    subject = str(msg.get("Subject", "")) or "(no subject)"
    body = _email_body(msg)
    return _doc(source, date, sender, body, title=subject, recipients=recipients, origin=origin)


def parse_mbox(path: Path) -> list[Doc]:
    docs: list[Doc] = []
    box = mailbox.mbox(str(path))
    box.lock()
    try:
        for msg in box:
            doc = _email_doc(msg, origin=path.name)
            if doc:
                docs.append(doc)
    finally:
        box.unlock()
        box.close()
    return docs


def parse_eml(path: Path) -> list[Doc]:
    msg = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    doc = _email_doc(msg, origin=path.name)
    return [doc] if doc else []


# ---------------------------------------------------------------------------
# WhatsApp
# ---------------------------------------------------------------------------

_IOS_LINE = re.compile(
    r"^\[(\d{1,2})/(\d{1,2})/(\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?"
    r"(?:\s*([APap])\.?[Mm]\.?)?\]\s*(.*)$"
)
_ANDROID_LINE = re.compile(
    r"^(\d{1,2})/(\d{1,2})/(\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::(\d{2}))?"
    r"(?:\s*([APap])\.?[Mm]\.?)?\s+-\s+(.*)$"
)
_SENDER = re.compile(r"^([^:\n]{1,80}?):\s(.*)$", re.DOTALL)
_MEDIA_ONLY = re.compile(
    r"^<?(media|image|video|audio|sticker|GIF|document|contact card|file) omitted>?$"
    r"|^(image|video|audio|sticker|GIF|document) attached$"
    r"|^<attached: .+>$",
    re.IGNORECASE,
)
_WA_SYSTEM = re.compile(
    r"(end-to-end encrypted|joined using|added you|added \w|changed the subject|changed this group"
    r"|created group|left$|Missed (voice|video) call|This message was deleted|security code"
    r"|changed their phone number|pinned a message|You were removed)",
    re.IGNORECASE,
)


def _wa_date(d: int, m: int, y: int, hh: int, mm: int, ss: Optional[str],
             ampm: Optional[str], order: str) -> Optional[datetime]:
    if y < 100:
        y += 2000 if y < 70 else 1900
    day, month = (d, m) if order == "dmy" else (m, d)
    if not (1 <= day <= 31 and 1 <= month <= 12):
        return None
    if ampm:
        hh = hh % 12 + (12 if ampm.lower() == "p" else 0)
    try:
        return datetime(y, month, day, hh, mm, int(ss or 0))
    except ValueError:
        return None


def is_whatsapp_export(text: str) -> bool:
    head = [ln for ln in text.splitlines()[:40] if ln.strip()][:10]
    hits = sum(1 for ln in head if _IOS_LINE.match(ln.strip("\u200e\u202f")) or _ANDROID_LINE.match(ln.strip("\u200e\u202f")))
    return hits >= 2


def parse_whatsapp(path: Path) -> list[Doc]:
    raw = read_text(path).replace("\u200e", "").replace("\u202f", " ")
    lines = raw.splitlines()

    # Infer the date order once for the whole file.
    firsts, seconds, has_ampm = [], [], False
    for ln in lines:
        m = _IOS_LINE.match(ln) or _ANDROID_LINE.match(ln)
        if m:
            firsts.append(int(m.group(1)))
            seconds.append(int(m.group(2)))
            has_ampm = has_ampm or bool(m.group(7))
    if any(v > 12 for v in firsts):
        order = "dmy"
    elif any(v > 12 for v in seconds):
        order = "mdy"
    else:
        order = "mdy" if has_ampm else "dmy"

    docs: list[Doc] = []
    cur_ts: Optional[datetime] = None
    cur_author = ""
    cur_lines: list[str] = []

    def flush() -> None:
        nonlocal cur_lines
        if not cur_lines or cur_ts is None:
            cur_lines = []
            return
        body = "\n".join(cur_lines).strip()
        cur_lines = []
        if _MEDIA_ONLY.match(body):
            return
        doc = _doc("whatsapp", cur_ts, cur_author, body, title=path.stem, origin=path.name)
        if doc:
            docs.append(doc)

    for ln in lines:
        m = _IOS_LINE.match(ln)
        if not m:
            m = _ANDROID_LINE.match(ln)
        if m:
            flush()
            d, mo, y, hh, mi, ss, ampm = (int(m.group(i)) if m.group(i) else None for i in range(1, 8))
            cur_ts = _wa_date(d, mo, y, hh, mi, ss, m.group(7), order)
            rest = m.group(8).strip()
            sm = _SENDER.match(rest)
            if sm and "http" not in sm.group(1).lower():
                cur_author = sm.group(1).strip()
                cur_lines = [sm.group(2)]
            elif _WA_SYSTEM.search(rest):
                cur_author = "system"
                cur_lines = []  # system event, skip
            else:
                cur_author = "me"  # the export owner writes without a name prefix
                cur_lines = [rest]
        elif cur_lines:
            cur_lines.append(ln)
    flush()
    return docs


# ---------------------------------------------------------------------------
# Telegram
# ---------------------------------------------------------------------------


def _tg_text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        out = []
        for part in value:
            if isinstance(part, str):
                out.append(part)
            elif isinstance(part, dict):
                out.append(str(part.get("text", "")))
        return "".join(out)
    return ""


def parse_telegram(path: Path) -> list[Doc]:
    try:
        data = json.loads(read_text(path))
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict) or not isinstance(data.get("messages"), list):
        return []
    chat_name = data.get("name") or path.stem
    docs: list[Doc] = []
    for msg in data["messages"]:
        if not isinstance(msg, dict) or msg.get("type") != "message":
            continue
        text = _tg_text(msg.get("text")).strip()
        if not text:
            continue
        ts = None
        raw_date = msg.get("date")
        if isinstance(raw_date, str):
            try:
                ts = datetime.fromisoformat(raw_date).replace(tzinfo=None)
            except ValueError:
                ts = None
        author = msg.get("from") or "me"
        doc = _doc("telegram", ts, author, text, title=chat_name, origin=path.name)
        if doc:
            docs.append(doc)
    return docs


# ---------------------------------------------------------------------------
# Notes
# ---------------------------------------------------------------------------


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    meta: dict = {}
    for line in text[3:end].splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            meta[k.strip().lower()] = v.strip().strip("'\"")
    return meta, text[end + 4:]


def _parse_dateish(value: str) -> Optional[datetime]:
    value = value.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(value[:19], fmt)
        except ValueError:
            continue
    return None


def parse_markdown(path: Path) -> list[Doc]:
    raw = read_text(path)
    meta, body = _parse_frontmatter(raw)
    title = meta.get("title") or meta.get("name") or ""
    if not title:
        m = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
        title = m.group(1).strip() if m else path.stem
    ts = _parse_dateish(meta.get("date") or meta.get("created") or meta.get("updated") or "")
    if ts is None:
        ts = datetime.fromtimestamp(path.stat().st_mtime)
    doc = _doc("note", ts, "me", body, title=title, origin=path.name)
    return [doc] if doc else []


def parse_html_note(path: Path) -> list[Doc]:
    raw = read_text(path)
    title_m = re.search(r"(?is)<title>(.*?)</title>", raw)
    title = unescape(title_m.group(1)).strip() if title_m else path.stem
    text = html_to_text(raw)
    ts = datetime.fromtimestamp(path.stat().st_mtime)
    doc = _doc("note", ts, "me", text, title=title, origin=path.name)
    return [doc] if doc else []


def parse_text_note(path: Path) -> list[Doc]:
    text = read_text(path)
    ts = datetime.fromtimestamp(path.stat().st_mtime)
    doc = _doc("note", ts, "me", text, title=path.stem, origin=path.name)
    return [doc] if doc else []


def parse_json_note(path: Path) -> list[Doc]:
    raw = read_text(path)
    try:
        data = json.loads(raw)
        pretty = json.dumps(data, ensure_ascii=False, indent=2)
    except json.JSONDecodeError:
        pretty = raw
    ts = datetime.fromtimestamp(path.stat().st_mtime)
    doc = _doc("note", ts, "me", pretty, title=path.stem, origin=path.name)
    return [doc] if doc else []


# ---------------------------------------------------------------------------
# registry
# ---------------------------------------------------------------------------

SUPPORTED = {".mbox", ".eml", ".txt", ".md", ".markdown", ".json", ".html", ".htm"}


def parse_file(path: Path) -> list[Doc]:
    ext = path.suffix.lower()
    try:
        if ext == ".mbox":
            return parse_mbox(path)
        if ext == ".eml":
            return parse_eml(path)
        if ext == ".md" or ext == ".markdown":
            return parse_markdown(path)
        if ext in (".html", ".htm"):
            return parse_html_note(path)
        if ext == ".json":
            tg = parse_telegram(path)
            return tg if tg else parse_json_note(path)
        if ext == ".txt":
            raw = read_text(path)
            if is_whatsapp_export(raw):
                return parse_whatsapp(path)
            return parse_text_note(path)
    except Exception as exc:  # a broken export should not kill the scan
        print(f"[ingest] skipped {path.name}: {exc}")
        return []
    return []


def iter_files(root: Path) -> Iterable[Path]:
    if root.is_file():
        yield root
        return
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in SUPPORTED:
            yield path


def ingest_paths(paths: Iterable[Path]) -> list[Doc]:
    docs: list[Doc] = []
    for path in paths:
        for file in iter_files(path):
            docs.extend(parse_file(file))
    return docs
