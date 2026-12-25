#!/usr/bin/env python3
"""FastAPI Interactive Server for BachatSetu (बचत-सेतु) — Multilingual Indian Medicine Bill
& Household Subsidy Savings Engine.

Built for the Sarvam Year-End Hackathon (Track 03: Save More Money) using:
  - Sarvam Document AI (`Sarvam Vision`, `/doc-ai/v1/job/parse`)
  - Sarvam Saaras v4 (`/speech-to-text` with pharmaceutical `keyterms`)
  - Sarvam Prism (`/v2/systemone` / `decisions.create` calibrated System-1 verification)
  - Sarvam Bulbul v4 (`/text-to-speech` regional voice summaries)
  - Mayura / Sarvam Translate (`/translate`, `/text-lid`)
  - Sarvam Token Factory (`gemma4` vision OCR & `embeddinggemma-2` `/v2/embeddings`)
  - Sarvam 105B (`/v1/chat/completions` grounded Doctor & Pharmacist checklist)
  - Samyama Graph (`Apache-2.0` pure-Rust HNSW + CSR Property Graph)
"""

from __future__ import annotations

import base64
from contextlib import asynccontextmanager
import os
from pathlib import Path
import threading
import time
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from bachatsetu.graph_engine import BachatSetuGraphEngine, INDIAN_STATES_AND_UTS
from bachatsetu.sample_bills import SAMPLE_BILLS, SAMPLE_VOICE_QUERIES
from bachatsetu.sarvam_client import SUPPORTED_LANGUAGES
from bachatsetu.ui_template import UI_HTML

from collections import defaultdict, deque


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    def _bg_load() -> None:
        try:
            engine.ensure_loaded()
        except Exception as exc:
            print(f"[warn] Deferred data load: {exc}")

    threading.Thread(target=_bg_load, daemon=True).start()
    yield


app = FastAPI(
    title="BachatSetu (बचत-सेतु) — Multilingual Medicine & Household Savings Engine (Sarvam AI + Samyama Graph)",
    version="1.0.0",
    lifespan=_lifespan,
)
engine = BachatSetuGraphEngine()

_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_RATE_LIMIT_PER_MIN = int(os.environ.get("BACHATSETU_RATE_LIMIT_PER_MIN", "60"))


def _client_ip(request: Request) -> str:
    return (
        request.headers.get("cf-connecting-ip")
        or request.headers.get("x-forwarded-for")
        or (request.client.host if request.client else "local")
    ).split(",")[0].strip()


def _check_rate_limit(client_ip: str) -> None:
    if client_ip in ("127.0.0.1", "::1", "testclient", "local"):
        return
    now = time.monotonic()
    dq = _RATE_BUCKETS[client_ip]
    while dq and (now - dq[0]) > 60.0:
        dq.popleft()
    if len(dq) >= _RATE_LIMIT_PER_MIN:
        raise HTTPException(status_code=429, detail="Rate limit exceeded (max 60 requests/min per IP).")
    dq.append(now)


def _extract_user_sarvam_key(request: Request) -> str | None:
    hdr = request.headers.get("x-sarvam-api-key", "").strip()
    return hdr if hdr else None


class MedicineLineInput(BaseModel):
    name: str
    monthly_units: float = 30.0
    billed_mrp: float = 0.0


class AnalyzeBasketRequest(BaseModel):
    items: list[MedicineLineInput] = Field(default_factory=list)
    freeform_query: str = ""
    state: str = "All India"
    age: int | None = None
    gender: str = "all"
    electricity_monthly_inr: float = 0.0
    target_language: str = "en-IN"
    use_prism: bool = True
    include_doctor_note: bool = False


class SpeakRequest(BaseModel):
    text: str
    language_code: str = "hi-IN"


class DemoVoiceRoundtripRequest(BaseModel):
    sample_voice_id: str
    target_language: str | None = None


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse(content=UI_HTML)


@app.get("/healthz")
def healthz() -> dict[str, Any]:
    st = engine.samyama_status()
    return {
        "ok": True,
        "service": "bachatsetu",
        "version": "1.0.0",
        "samyama_graph": st,
        "sarvam_telemetry": engine.sarvam.get_telemetry(),
    }


@app.get("/api/bootstrap")
def api_bootstrap() -> dict[str, Any]:
    engine.ensure_loaded()
    return {
        "states": INDIAN_STATES_AND_UTS,
        "languages": [
            {"code": code, **meta} for code, meta in SUPPORTED_LANGUAGES.items()
        ],
        "sample_bills": SAMPLE_BILLS,
        "sample_voice_queries": SAMPLE_VOICE_QUERIES,
        "stats": engine.stats,
        "samyama_graph": engine.samyama_status(),
        "sarvam": engine.sarvam.get_telemetry(),
        "eval_report": engine.get_eval_report(),
    }


@app.get("/api/autocomplete")
def api_autocomplete(q: str = "", limit: int = 10) -> dict[str, Any]:
    return {"query": q, "results": engine.autocomplete_medicines(q, limit=max(1, min(20, limit)))}


@app.post("/api/analyze")
def api_analyze(req: AnalyzeBasketRequest, request: Request) -> dict[str, Any]:
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    items_dicts = [it.model_dump() for it in req.items]
    return engine.analyze_basket(
        items=items_dicts,
        freeform_query=req.freeform_query,
        state=req.state,
        age=req.age,
        gender=req.gender,
        electricity_monthly_inr=req.electricity_monthly_inr,
        target_language=req.target_language,
        use_prism=req.use_prism,
        include_doctor_note=req.include_doctor_note,
        api_key_override=user_key,
    )


@app.post("/api/speak")
def api_speak(req: SpeakRequest, request: Request) -> JSONResponse:
    _check_rate_limit(_client_ip(request))
    txt = req.text.strip()
    if not txt:
        raise HTTPException(status_code=400, detail="Text must not be empty.")
    user_key = _extract_user_sarvam_key(request)
    res = engine.sarvam.synthesize_speech_bulbul(
        text=txt[:480],
        language_code=req.language_code,
        api_key_override=user_key,
    )
    if not res.get("ok"):
        return JSONResponse(status_code=200, content=res)
    return JSONResponse(status_code=200, content=res)


@app.post("/api/voice-query")
async def api_voice_query(
    request: Request,
    audio: UploadFile = File(...),
    state: str = Form("All India"),
    target_language: str = Form("hi-IN"),
) -> dict[str, Any]:
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio upload.")
    if len(audio_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio exceeds 8 MB limit.")

    stt = engine.sarvam.transcribe_speech_saaras(
        audio_bytes=audio_bytes,
        filename=audio.filename or "voice.webm",
        content_type=audio.content_type or "audio/webm",
        mode="transcribe",
        api_key_override=user_key,
    )
    if not stt.get("ok") or not stt.get("transcript"):
        return {"ok": False, "stt": stt, "error": stt.get("error") or "Could not transcribe speech."}

    detected_lang = stt.get("language_code") or target_language
    eff_lang = detected_lang if detected_lang in SUPPORTED_LANGUAGES else target_language
    analysis = engine.analyze_basket(
        freeform_query=stt["transcript"],
        state=state,
        target_language=eff_lang,
        use_prism=True,
        include_doctor_note=True,
        api_key_override=user_key,
    )
    return {
        "ok": True,
        "stt": stt,
        "analysis": analysis,
    }


@app.post("/api/demo-voice-roundtrip")
def api_demo_voice_roundtrip(req: DemoVoiceRoundtripRequest, request: Request) -> dict[str, Any]:
    """Synthesize a regional citizen voice note with Bulbul v4, transcribe it live with Saaras v4,
    and run full Samyama Graph + Sarvam Prism savings analysis!"""
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    sample = next((v for v in SAMPLE_VOICE_QUERIES if v["id"] == req.sample_voice_id), None)
    if sample is None:
        raise HTTPException(status_code=404, detail="Unknown sample_voice_id.")

    tts = engine.sarvam.synthesize_speech_bulbul(
        text=sample["text"],
        language_code=sample["lang"],
        api_key_override=user_key,
    )
    stt: dict[str, Any] = {"ok": False}
    transcript_to_use = sample["text"]
    if tts.get("ok") and tts.get("audio_base64"):
        mp3_bytes = base64.b64decode(tts["audio_base64"])
        stt = engine.sarvam.transcribe_speech_saaras(
            audio_bytes=mp3_bytes,
            filename=f"{sample['id']}.mp3",
            content_type="audio/mpeg",
            mode="transcribe",
            api_key_override=user_key,
        )
        if stt.get("ok") and stt.get("transcript"):
            transcript_to_use = stt["transcript"]

    out_lang = req.target_language or sample["lang"]
    analysis = engine.analyze_basket(
        freeform_query=transcript_to_use,
        target_language=out_lang,
        use_prism=True,
        include_doctor_note=True,
        api_key_override=user_key,
    )
    return {
        "ok": True,
        "sample": sample,
        "citizen_audio": tts,
        "saaras_stt": stt,
        "analysis": analysis,
    }


@app.post("/api/scan-bill")
async def api_scan_bill(
    request: Request,
    file: UploadFile = File(...),
    state: str = Form("All India"),
    target_language: str = Form("en-IN"),
) -> dict[str, Any]:
    """Scan an uploaded pharmacy bill image (Token Factory Vision) or PDF invoice (Sarvam Document AI)."""
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")
    if len(raw_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Uploaded document exceeds 10 MB limit.")

    doc_res = engine.sarvam.extract_bill_items_from_document(
        file_bytes=raw_bytes,
        filename=file.filename or "bill.png",
        mime_type=file.content_type or "image/png",
        language=target_language if target_language != "en-IN" else "hi-IN",
        api_key_override=user_key,
    )
    if not doc_res.get("ok"):
        return {"ok": False, "document_ai": doc_res, "error": doc_res.get("error") or "Failed to extract bill."}

    eff_state = state
    if eff_state == "All India" and doc_res.get("state_hint") in INDIAN_STATES_AND_UTS:
        eff_state = doc_res["state_hint"]

    analysis = engine.analyze_basket(
        items=doc_res.get("items", []),
        state=eff_state,
        electricity_monthly_inr=float(doc_res.get("electricity_monthly_inr") or 0.0),
        target_language=target_language,
        use_prism=True,
        include_doctor_note=True,
        api_key_override=user_key,
    )
    return {
        "ok": True,
        "document_ai": doc_res,
        "analysis": analysis,
    }


@app.get("/api/eval")
def api_eval() -> dict[str, Any]:
    return {
        "eval_report": engine.get_eval_report(),
        "samyama_graph": engine.samyama_status(),
        "sarvam_telemetry": engine.sarvam.get_telemetry(),
    }
