import json
import mailbox
from datetime import datetime
from email.message import EmailMessage

from app.ingest import (
    ingest_paths,
    parse_markdown,
    parse_mbox,
    parse_telegram,
    parse_whatsapp,
)


def test_whatsapp_android_export(tmp_path):
    chat = tmp_path / "Sofia.txt"
    chat.write_text(
        "12/03/2016, 14:23 - Messages and calls are end-to-end encrypted.\n"
        "12/03/2016, 14:23 - Sofia: hola!\n"
        "12/03/2016, 14:24 - Nos vemos mañana\n"
        "continuación multilínea\n"
        "12/03/2016, 14:25 - Sofia: <Media omitted>\n"
        "12/03/2016, 14:26 - Sofia: otro\n",
        encoding="utf-8",
    )
    docs = parse_whatsapp(chat)
    assert len(docs) == 3
    assert docs[0].author == "Sofia"
    assert docs[1].author == "me"  # the export owner writes without a name prefix
    assert "continuación multilínea" in docs[1].text
    assert docs[0].ts == datetime(2016, 3, 12, 14, 23)


def test_whatsapp_date_order_with_ampm(tmp_path):
    chat = tmp_path / "US.txt"
    chat.write_text(
        "03/12/2016, 2:00 PM - Jess: hello\n"
        "03/13/2016, 9:15 AM - Jess: later\n",
        encoding="utf-8",
    )
    docs = parse_whatsapp(chat)
    assert docs[0].ts == datetime(2016, 3, 12, 14, 0)
    assert docs[1].ts == datetime(2016, 3, 13, 9, 15)


def test_mbox_parsing_and_quote_stripping(tmp_path):
    path = tmp_path / "mail.mbox"
    box = mailbox.mbox(str(path))
    for subject, body in [
        ("Re: trip", "Sounds good!\n\nOn Tue, Mar 1, 2016 at 10:00 Alex <a@x.com> wrote:\n> old plan\n> more"),
        ("lunch", "Lunch?"),
    ]:
        msg = EmailMessage()
        msg["From"] = "Sofia <sofia@example.com>"
        msg["To"] = "Alex <alex@example.com>"
        msg["Subject"] = subject
        msg["Date"] = "Tue, 01 Mar 2016 10:00:00 -0800"
        msg.set_content(body)
        box.add(msg)
    box.close()

    docs = parse_mbox(path)
    assert len(docs) == 2
    first = next(d for d in docs if d.title == "Re: trip")
    assert "Sounds good!" in first.text
    assert "old plan" not in first.text


def test_telegram_json(tmp_path):
    path = tmp_path / "chat.json"
    payload = {
        "name": "Mario Fuentes",
        "messages": [
            {"type": "message", "date": "2016-04-10T22:14:00", "from": "Mario", "text": "hey"},
            {"type": "service", "date": "2016-04-10T22:15:00", "action": "create_group"},
            {
                "type": "message",
                "date": "2016-04-10T22:16:00",
                "text": [{"type": "bold", "text": "Alex"}, " here", {"type": "italic", "text": "!"}],
            },
        ],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    docs = parse_telegram(path)
    assert len(docs) == 2
    assert docs[0].author == "Mario"
    assert docs[1].author == "me"
    assert docs[1].text == "Alex here!"


def test_markdown_frontmatter(tmp_path):
    path = tmp_path / "note.md"
    path.write_text("---\ntitle: Remote work\ndate: 2020-06-14\n---\n\nI love it.", encoding="utf-8")
    docs = parse_markdown(path)
    assert docs[0].title == "Remote work"
    assert docs[0].ts == datetime(2020, 6, 14)
    assert "I love it." in docs[0].text


def test_html_note_and_directory_scan(tmp_path):
    note = tmp_path / "Apple Note.html"
    note.write_text(
        "<html><head><title>Groceries</title></head><body><p>milk</p><div>eggs</div></body></html>",
        encoding="utf-8",
    )
    (tmp_path / "ignored.csv").write_text("a,b\n1,2", encoding="utf-8")
    docs = ingest_paths([tmp_path])
    assert len(docs) == 1
    assert docs[0].title == "Groceries"
    assert "milk" in docs[0].text and "eggs" in docs[0].text
