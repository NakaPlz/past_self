from __future__ import annotations

import shutil
import zipfile
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import CORPUS_PATH, DEFAULT_CONTEXT_BUDGET, RAW_DIR, ensure_dirs
from .corpus import Corpus
from .ingest import ingest_paths
from .queries import ask
from .savant import SavantError

app = FastAPI(title="PastSelf", description="Ask your past self anything.")
STATIC = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=STATIC), name="static")

UPLOAD_DIR = RAW_DIR / "uploads"

state: dict = {"corpus": Corpus.load()}

EMPTY_STATS = {
    "documents": 0, "owner": None, "sources": {}, "years": {},
    "first": None, "last": None, "tokens": 0,
}


class ScanRequest(BaseModel):
    owner: Optional[str] = None


class ResetRequest(BaseModel):
    delete_files: bool = True


class AskRequest(BaseModel):
    mode: str
    topic: str = ""
    question: str = ""
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    sources: Optional[list[str]] = None
    budget_tokens: int = DEFAULT_CONTEXT_BUDGET
    lang: str = "en"
    reasoning: Optional[str] = None


def _rebuild(owner: Optional[str] = None) -> Corpus:
    docs = ingest_paths([RAW_DIR])
    if not docs:
        raise HTTPException(
            status_code=400,
            detail="No supported documents found in data/raw. Upload exports "
            "(.mbox, .txt, .json, .md, .html or a .zip of them) first.",
        )
    corpus = Corpus(docs, owner=owner)
    corpus.save()
    state["corpus"] = corpus
    return corpus


def _unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    for i in range(1, 1000):
        candidate = path.with_name(f"{path.stem}-{i}{path.suffix}")
        if not candidate.exists():
            return candidate
    raise HTTPException(status_code=400, detail=f"Too many files named {path.name}")


def _safe_extract(zip_path: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    target = target.resolve()
    with zipfile.ZipFile(zip_path) as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            member_path = (target / member.filename).resolve()
            if not member_path.is_relative_to(target):
                raise HTTPException(status_code=400, detail=f"Unsafe path in zip: {member.filename}")
        zf.extractall(target)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/api/stats")
def stats() -> dict:
    corpus: Optional[Corpus] = state["corpus"]
    return corpus.stats() if corpus else EMPTY_STATS


@app.get("/api/files")
def files() -> list[dict]:
    ensure_dirs()
    out = []
    for path in sorted(RAW_DIR.rglob("*")):
        name = path.name
        if path.is_file() and not name.startswith(".") and not name.endswith(".lock"):
            out.append({"name": path.relative_to(RAW_DIR).as_posix(), "size": path.stat().st_size})
    return out


@app.post("/api/upload")
async def upload(files: list[UploadFile] = File(...)) -> dict:
    ensure_dirs()
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []
    for f in files:
        name = Path(f.filename or "upload").name or "upload"
        dest = _unique_path(UPLOAD_DIR / name)
        with dest.open("wb") as out:
            shutil.copyfileobj(f.file, out, length=1024 * 1024)
        if dest.suffix.lower() == ".zip":
            target = _unique_path(UPLOAD_DIR / dest.stem)
            try:
                _safe_extract(dest, target)
            finally:
                dest.unlink(missing_ok=True)
            saved.append(f"{dest.name} (extracted)")
        else:
            saved.append(dest.name)

    existing: Optional[Corpus] = state["corpus"]
    try:
        return {"saved": saved, "stats": _rebuild().stats()}
    except HTTPException:
        return {"saved": saved, "stats": existing.stats() if existing else None}


@app.post("/api/scan")
def scan(req: ScanRequest) -> dict:
    ensure_dirs()
    return _rebuild(req.owner).stats()


@app.post("/api/reset")
def reset(req: ResetRequest) -> dict:
    state["corpus"] = None
    CORPUS_PATH.unlink(missing_ok=True)
    if req.delete_files:
        shutil.rmtree(RAW_DIR, ignore_errors=True)
        ensure_dirs()
    return {"ok": True}


@app.post("/api/ask")
def ask_endpoint(req: AskRequest) -> dict:
    corpus: Optional[Corpus] = state["corpus"]
    if not corpus:
        raise HTTPException(status_code=400, detail="No archive loaded. Upload your exports first.")
    reasoning = req.reasoning if req.reasoning in ("low", "high", "max") else None
    try:
        answer = ask(
            corpus,
            req.mode,
            topic=req.topic,
            question=req.question,
            year_from=req.year_from,
            year_to=req.year_to,
            sources=req.sources,
            budget_tokens=req.budget_tokens,
            lang=req.lang,
            reasoning_effort=reasoning,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except SavantError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "mode": answer.mode,
        "text": answer.text,
        "data": answer.data,
        "citations": answer.citations,
        "context": answer.context,
        "usage": answer.usage,
    }
