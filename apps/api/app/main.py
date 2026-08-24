"""FastAPI app. Local-only boundaries, no stack traces to clients."""

from __future__ import annotations

import logging
import os
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import db, pipeline, quality
from .provider import OllamaProvider
from .schemas import (
    AnalyzeRequest,
    HistoryItem,
    StyleProfileCreate,
    StyleProfileOut,
    SystemStatus,
    TransformRequest,
    TransformResponse,
)
from .spans import escape_close_tags
from .styles import extract_features, summarize

VERSION = "0.1.0"
MAX_BODY_CHARS = int(os.getenv("MAX_INPUT_CHARS", "200000"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("authorship")

app = FastAPI(title="Authorship Engine", version=VERSION, docs_url="/docs")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled(request: Request, exc: Exception):
    rid = getattr(request.state, "request_id", "unknown")
    # never leak document bodies or tracebacks; full detail stays in local logs
    log.error("request %s failed: %s: %s", rid, type(exc).__name__, exc)
    return JSONResponse(status_code=500, content={"detail": f"Internal error ({rid}). See server logs."})


@app.middleware("http")
async def request_context(request: Request, call_next):
    request.state.request_id = uuid.uuid4().hex[:8]
    body = await request.body()
    if len(body) > MAX_BODY_CHARS * 4:
        return JSONResponse(status_code=413, content={"detail": "Request too large."})
    response = await call_next(request)
    response.headers["X-Request-Id"] = request.state.request_id
    return response


def _provider() -> OllamaProvider:
    p = OllamaProvider()
    if not p.available():
        raise HTTPException(
            status_code=503,
            detail=(
                "Ollama is not reachable at "
                f"{p.host}. Start it with `ollama serve`, then pull a model: `ollama pull {p.model}`."
            ),
        )
    return p


@app.get("/api/v1/health")
def health():
    return {"status": "ok", "version": VERSION}


@app.get("/api/v1/system", response_model=SystemStatus)
def system():
    p = OllamaProvider()
    up = p.available()
    installed = p.installed_models() if up else []
    db_status = "healthy"
    try:
        db.init_db()
    except Exception:  # noqa: BLE001
        db_status = "error"
    rec = _recommend(installed)
    return SystemStatus(
        api="healthy",
        database=db_status,
        inference_runtime="ollama" if up else "unavailable",
        writing_model_installed=any(m.startswith(p.model.split(":")[0]) for m in installed),
        embedding_model_installed=any(m.startswith("nomic-embed-text") for m in installed),
        installed_models=installed,
        recommended_model=rec,
        version=VERSION,
    )


def _recommend(installed: list[str]) -> str:
    if any(m == "qwen3:4b" or m.startswith("qwen3:4b") for m in installed):
        return "qwen3:4b"
    if any(m.startswith("qwen3") for m in installed):
        return next(m for m in installed if m.startswith("qwen3"))
    return "qwen3:4b"


@app.get("/api/v1/models")
def models():
    p = OllamaProvider()
    if not p.available():
        return {"runtime": "unavailable", "installed": [], "recommended": None}
    inst = p.installed_models()
    return {"runtime": "ollama", "installed": inst, "recommended": _recommend(inst)}


@app.post("/api/v1/analyze")
def analyze(req: AnalyzeRequest):
    return pipeline.analyze(escape_close_tags(req.text))


@app.post("/api/v1/transform")
def transform(req: TransformRequest):
    provider = _provider()
    if req.mode not in pipeline.MODES:
        raise HTTPException(status_code=422, detail=f"mode must be one of {sorted(pipeline.MODES)}")
    try:
        result = pipeline.transform(
            req.text,
            mode=req.mode,
            provider=provider,
            style_profile_id=req.style_profile_id,
            preserve_numbers=req.preserve_numbers,
            preserve_citations=req.preserve_citations,
            preserve_quotes=req.preserve_quotes,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return TransformResponse(**result)


class QualityCheckRequest(BaseModel):
    original: str
    transformed: str


@app.post("/api/v1/quality/check")
def quality_check(req: QualityCheckRequest):
    rep = quality.check(req.original, req.transformed, provider=None)
    return rep.as_dict()


@app.get("/api/v1/style-profiles", response_model=list[StyleProfileOut])
def get_profiles():
    return db.list_profiles()


@app.post("/api/v1/style-profiles", response_model=StyleProfileOut, status_code=201)
def post_profile(body: StyleProfileCreate):
    cleaned = [escape_close_tags(s.strip()) for s in body.samples if s.strip()]
    feats = extract_features(cleaned)
    summary = summarize(feats)
    pid = db.create_profile(body.name, cleaned, feats, summary)
    return db.get_profile(pid)


@app.get("/api/v1/style-profiles/{pid}", response_model=StyleProfileOut)
def profile_detail(pid: int):
    prof = db.get_profile(pid)
    if not prof:
        raise HTTPException(status_code=404, detail="Profile not found.")
    return prof


@app.delete("/api/v1/style-profiles/{pid}", status_code=204)
def remove_profile(pid: int):
    if not db.delete_profile(pid):
        raise HTTPException(status_code=404, detail="Profile not found.")


@app.get("/api/v1/history", response_model=list[HistoryItem])
def get_history():
    return db.list_history()


@app.get("/api/v1/history/{tid}")
def get_item(tid: int):
    item = db.get_transformation(tid)
    if not item:
        raise HTTPException(status_code=404, detail="Not found.")
    return item


@app.delete("/api/v1/history/{tid}", status_code=204)
def delete_item(tid: int):
    if not db.delete_transformation(tid):
        raise HTTPException(status_code=404, detail="Not found.")


@app.delete("/api/v1/history", status_code=204)
def clear_history():
    db.clear_history()


@app.post("/api/v1/settings/history")
def set_history(body: dict):
    enabled = bool(body.get("enabled", True))
    db.set_history_enabled(enabled)
    return {"history_enabled": db.history_enabled()}


@app.get("/api/v1/settings")
def settings():
    try:
        h = db.history_enabled()
    except Exception:  # noqa: BLE001
        db.init_db()
        h = db.history_enabled()
    return {"history_enabled": h}


db.init_db()
