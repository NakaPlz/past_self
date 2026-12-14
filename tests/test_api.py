import io
import zipfile

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def write_sample(tmp_path):
    path = tmp_path / "chat.txt"
    path.write_text(
        "12/03/2016, 14:23 - Sofia: hola\n12/03/2016, 14:24 - owner line\n",
        encoding="utf-8",
    )
    return path


def clean():
    client.post("/api/reset", json={"delete_files": True})


def test_index_serves_ui():
    assert client.get("/").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_upload_stats_files_and_reset(tmp_path):
    clean()
    path = write_sample(tmp_path)
    with path.open("rb") as fh:
        r = client.post("/api/upload", files=[("files", (path.name, fh, "text/plain"))])
    assert r.status_code == 200
    assert r.json()["stats"]["documents"] == 2

    files = client.get("/api/files").json()
    assert len(files) == 1
    assert files[0]["name"].endswith("chat.txt")
    assert client.get("/api/stats").json()["documents"] == 2

    assert client.post("/api/scan", json={}).status_code == 200
    assert client.post("/api/reset", json={"delete_files": True}).status_code == 200
    assert client.get("/api/stats").json()["documents"] == 0
    assert client.post("/api/scan", json={}).status_code == 400
    clean()


def test_zip_slip_rejected():
    clean()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../../evil.txt", "nope")
    buf.seek(0)
    r = client.post("/api/upload", files=[("files", ("evil.zip", buf, "application/zip"))])
    assert r.status_code == 400
    assert "Unsafe path" in r.json()["detail"]
    clean()


def test_ask_endpoint_with_fake_savant(monkeypatch, tmp_path):
    clean()
    path = write_sample(tmp_path)
    with path.open("rb") as fh:
        client.post("/api/upload", files=[("files", (path.name, fh, "text/plain"))])

    class FakeSavant:
        last_usage = {}

        def __init__(self, *args, **kwargs):
            pass

        def complete(self, *args, **kwargs):
            return "The answer [DOC:deadbeef]."

    monkeypatch.setattr("app.queries.Savant", FakeSavant)
    r = client.post("/api/ask", json={"mode": "chat", "question": "hola?", "lang": "es", "reasoning": "low"})
    assert r.status_code == 200
    body = r.json()
    assert body["mode"] == "chat"
    assert body["context"]["documents_used"] == 2
    clean()
