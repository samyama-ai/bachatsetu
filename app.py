#!/usr/bin/env python3
"""FastAPI Interactive Server for BachatSetu v2.4.0 (बचत-सेतु) — Multilingual Indian Medicine Bill,
Official 22,306 PMBJP Kendra Store Locator & Household Subsidy Savings Engine.

Built for the Sarvam Year-End Hackathon (Track 03: Save More Money) using all 11 Sarvam AI products:
  1. Sarvam Document AI (`Sarvam Vision`, `/doc-ai/v1/job/parse`)
  2. Sarvam Saaras v4 (`/speech-to-text` with pharmaceutical `keyterms`)
  3. Sarvam Dictate (`/v2/dictate` structured JSON prescription extraction with spoken self-correction)
  4. Sarvam Prism (`/v2/systemone` / `decisions.create` calibrated System-1 verification)
  5. Sarvam Bulbul v4 (`/text-to-speech` regional voice summaries)
  6. Sarvam Content Studio (`/voices/clone` stateless consent-gated caregiver voice notes)
  7. Mayura / Sarvam Translate (`/translate`, `/text-lid`)
  8. Sarvam Token Factory (`gemma4` vision OCR & `embeddinggemma-2` `/v2/embeddings`)
  9. Sarvam 105B (`/v1/chat/completions` grounded Doctor & Pharmacist checklist)
  10. Sarvam Voice Agents (`Samvaad`, `sarvam-conv-ai-sdk` lifecycle `SarvamOnStartTool` / `SarvamTool` / `SarvamOnEndTool` + HTTPS & Standard Webhooks)
  11. Sarvam Cowork (`sarvam-managed-agents` `SarvamManagedAgents` + `cowork/SKILL.md` + Remote Streamable HTTP MCP `POST /mcp`)
  + Samyama Graph (`Apache-2.0` pure-Rust HNSW + CSR Property Graph)
"""

from __future__ import annotations

import base64
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import os
from pathlib import Path
import threading
import time
from typing import Any

from fastapi import FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from bachatsetu.cowork_agent import (
    COWORK_SKILL_NAME,
    DEPLOYED_COWORK_AGENT_ID,
    DEPLOYED_COWORK_MCP_ID,
    DEPLOYED_COWORK_SKILL_ID,
    MCP_TOOLS_SCHEMA,
    PUBLIC_MCP_URL,
    get_cowork_live_settings,
    handle_mcp_jsonrpc,
    load_cowork_skill_markdown,
    run_cowork_household_audit,
)
from bachatsetu.family_dossier import render_offline_family_dossier_html
from bachatsetu.refill_ledger import build_2027_refill_ledger
from bachatsetu.graph_engine import (
    INDIAN_STATES_AND_UTS,
    BachatSetuGraphEngine,
    normalize_state_name,
)
from bachatsetu.sample_bills import SAMPLE_BILLS, SAMPLE_VOICE_QUERIES
from bachatsetu.samvaad_voice_agent import (
    execute_samvaad_helpline_turn,
    get_samvaad_live_settings,
    mint_samvaad_single_use_call_url,
    verify_standard_webhook_hmac,
)
from bachatsetu.sarvam_client import SUPPORTED_LANGUAGES
from bachatsetu.ui_template import UI_HTML

ROOT_DIR = Path(__file__).resolve().parent
DEMO_VIDEO_PATH = ROOT_DIR / "extra" / "bachatsetu-walkthrough.mp4"
DEMO_GIF_PATH = ROOT_DIR / "extra" / "bachatsetu-preview.gif"
DECK_PDF_PATH = ROOT_DIR / "extra" / "BachatSetu_Sarvam_Hackathon_Deck.pdf"
SAMPLE_PDF_PATH = ROOT_DIR / "extra" / "sample_chennai_600004_invoice.pdf"
TTS_SAMPLE_MP3_PATH = ROOT_DIR / "extra" / "bulbul_pharma_pin_sample.mp3"

engine = BachatSetuGraphEngine()


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    def _bg_load() -> None:
        try:
            engine.ensure_loaded()
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                engine._encode_query_384("warmup health insurance medicine solar subsidy")
                if engine.sarvam.has_key():
                    for p in SAMPLE_BILLS:
                        engine.analyze_basket(
                            items=p["items"],
                            state=p["state"],
                            pin_code=p.get("pin_code", ""),
                            age=p["age"],
                            gender=p["gender"],
                            electricity_monthly_inr=p["electricity_monthly_inr"],
                            target_language=p["language_code"],
                            use_prism=True,
                        )
        except Exception as exc:
            print(f"[warn] Deferred data load: {exc}")

    threading.Thread(target=_bg_load, daemon=True).start()
    yield


app = FastAPI(
    title="BachatSetu (बचत-सेतु) v2.7.0 — Multilingual Family Medicine, Kendra Locator, Cowork & Voice Agent Savings Engine",
    version="2.7.0",
    lifespan=_lifespan,
)

_RATE_BUCKETS: dict[str, deque[float]] = defaultdict(deque)
_RATE_LIMIT_PER_MIN = int(os.environ.get("BACHATSETU_RATE_LIMIT_PER_MIN", "75"))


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
        raise HTTPException(status_code=429, detail="Rate limit exceeded (max 75 requests/min per IP).")
    dq.append(now)


def _extract_user_sarvam_key(request: Request) -> str | None:
    hdr = request.headers.get("x-sarvam-api-key", "").strip()
    return hdr if hdr else None


class MedicineLineInput(BaseModel):
    name: str
    monthly_units: float = 30.0
    member: str = "Family"
    billed_mrp: float = 0.0
    billed_line_total_inr: float = 0.0


class AnalyzeBasketRequest(BaseModel):
    items: list[MedicineLineInput] = Field(default_factory=list)
    freeform_query: str = ""
    state: str = "All India"
    pin_code: str = ""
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


class CypherReadRequest(BaseModel):
    query: str


class SamvaadVerifyMedicineToolRequest(BaseModel):
    medicine_query: str
    state: str = "All India"
    pin_code: str = ""
    language_code: str = "hi-IN"


class SamvaadHelplineTurnRequest(BaseModel):
    caller_utterance: str
    state: str = "Delhi"
    pin_code: str = "110001"
    language_code: str = "hi-IN"
    synthesize_audio: bool = True
    samvaad_org_id: str = ""
    samvaad_workspace_id: str = ""
    samvaad_app_id: str = ""


class CoworkHouseholdAuditRequest(BaseModel):
    items: list[MedicineLineInput] = Field(default_factory=list)
    medicine_query: str = ""
    state: str = "Delhi"
    pin_code: str = "110001"
    age: int = 72
    electricity_monthly_inr: float = 2400.0
    target_language: str = "en-IN"


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    return HTMLResponse(content=UI_HTML)


@app.api_route("/demo.mp4", methods=["GET", "HEAD"])
def serve_demo_video():
    if not DEMO_VIDEO_PATH.exists():
        raise HTTPException(status_code=404, detail="Walkthrough video not yet generated.")
    return FileResponse(DEMO_VIDEO_PATH, media_type="video/mp4")


@app.api_route("/preview.gif", methods=["GET", "HEAD"])
def serve_preview_gif():
    if not DEMO_GIF_PATH.exists():
        raise HTTPException(status_code=404, detail="Preview GIF not yet generated.")
    return FileResponse(DEMO_GIF_PATH, media_type="image/gif")


@app.api_route("/deck.pdf", methods=["GET", "HEAD"])
def serve_deck_pdf():
    if not DECK_PDF_PATH.exists():
        raise HTTPException(status_code=404, detail="Presentation deck PDF not yet generated.")
    return FileResponse(DECK_PDF_PATH, media_type="application/pdf")


@app.api_route("/sample_invoice.pdf", methods=["GET", "HEAD"])
def serve_sample_invoice_pdf():
    """Serve pre-compiled vector Chennai PIN 600004 PDF pharmacy tax invoice for 1-click Sarvam Document AI testing."""
    if not SAMPLE_PDF_PATH.exists():
        raise HTTPException(status_code=404, detail="Sample PDF invoice not found.")
    return FileResponse(SAMPLE_PDF_PATH, media_type="application/pdf")


@app.api_route("/tts_sample.mp3", methods=["GET", "HEAD"])
def serve_tts_sample_mp3():
    """Serve public Bulbul pharmaceutical & PIN-code prosody sample audio for speech evaluation."""
    if not TTS_SAMPLE_MP3_PATH.exists():
        raise HTTPException(status_code=404, detail="TTS sample MP3 not found.")
    return FileResponse(TTS_SAMPLE_MP3_PATH, media_type="audio/mpeg")


@app.get("/healthz")
def healthz() -> dict[str, Any]:
    st = engine.samyama_status()
    return {
        "ok": True,
        "service": "bachatsetu",
        "version": app.version,
        "samyama_graph": st,
        "sarvam_telemetry": engine.sarvam.get_telemetry(),
        "mcp_connector": {
            "url": PUBLIC_MCP_URL,
            "cowork_mcp_app_id": DEPLOYED_COWORK_MCP_ID,
            "cowork_agent_id": DEPLOYED_COWORK_AGENT_ID,
            "cowork_skill_id": DEPLOYED_COWORK_SKILL_ID,
            "tools": [t["name"] for t in MCP_TOOLS_SCHEMA],
            "cowork_skill": COWORK_SKILL_NAME,
        },
        "cowork_managed_agent": get_cowork_live_settings(),
        "samvaad_voice_agent": get_samvaad_live_settings(),
        "resilience": {
            "sqlite_content_addressed_cache": True,
            "byo_sarvam_api_key_header": "X-Sarvam-Api-Key",
            "prism_fail_closed_zero_rupee_safety_guard": True,
            "stateless_voice_clone_consent_gate_zero_retention": True,
            "standard_webhooks_hmac_sha256": True,
            "cowork_server_side_remote_mcp_plus_deterministic_fallback": True,
            "kendra_directory_pii_scrubbed": True,
        },
        "assets": {
            "demo_mp4": DEMO_VIDEO_PATH.exists(),
            "deck_pdf": DECK_PDF_PATH.exists(),
        },
    }


@app.get("/api/bootstrap")
def api_bootstrap() -> dict[str, Any]:
    engine.ensure_loaded()
    return {
        "states": INDIAN_STATES_AND_UTS,
        "languages": [{"code": code, **meta} for code, meta in SUPPORTED_LANGUAGES.items()],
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


@app.get("/api/kendras")
def api_kendras(pin: str = "", state: str = "All India", q: str = "", limit: int = 6) -> dict[str, Any]:
    return engine.search_nearby_kendras(
        pin_code=pin,
        state=state,
        district_or_query=q,
        limit=max(1, min(20, limit)),
    )


@app.post("/api/cypher")
def api_cypher(req: CypherReadRequest, request: Request) -> dict[str, Any]:
    _check_rate_limit(_client_ip(request))
    return engine.run_readonly_cypher(req.query)


@app.post("/api/samvaad/verify-medicine")
def api_samvaad_verify_medicine_tool(req: SamvaadVerifyMedicineToolRequest, request: Request) -> dict[str, Any]:
    """Mid-call HTTPS API tool webhook for Sarvam Voice Agents (Samvaad) phone/web calling agents.

    Returns concise, speakable variable bindings (`speakable_reply`, `monthly_brand_inr`,
    `monthly_janaushadhi_inr`, `annual_savings_inr`, `nearest_kendra_code`, `nearest_kendra_address`)
    ready to map directly into Samvaad output variables.
    """
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    res = engine.analyze_basket(
        freeform_query=req.medicine_query,
        state=req.state,
        pin_code=req.pin_code,
        target_language=req.language_code,
        use_prism=True,
        include_doctor_note=False,
        api_key_override=user_key,
    )
    if res.get("abstained"):
        return {
            "ok": True,
            "abstained": True,
            "speakable_reply": res.get("abstain_reason", ""),
            "annual_savings_inr": 0,
            "nearest_kendra_code": "",
            "nearest_kendra_address": "",
        }
    totals = res.get("totals") or {}
    kendras = (res.get("nearby_kendras") or {}).get("results") or []
    first_k = kendras[0] if kendras else {}
    return {
        "ok": True,
        "abstained": False,
        "state": res.get("state", "All India"),
        "pin_code": res.get("pin_code", ""),
        "monthly_brand_inr": totals.get("monthly_brand_inr", 0),
        "monthly_janaushadhi_inr": totals.get("monthly_pmbjp_inr", 0),
        "annual_savings_inr": totals.get("annual_medicine_savings_inr", 0),
        "savings_pct": totals.get("savings_pct", 0),
        "verified_match_count": totals.get("verified_match_count", 0),
        "safety_blocked_count": totals.get("safety_blocked_count", 0),
        "nearest_kendra_code": first_k.get("code", ""),
        "nearest_kendra_address": f"{first_k.get('address', '')}, {first_k.get('district', '')} {first_k.get('pin', '')}".strip(", "),
        "speakable_reply": res.get("localized_summary") or res.get("english_summary", ""),
    }


@app.get("/api/samvaad/settings")
def api_samvaad_settings() -> dict[str, Any]:
    """Return deployed Samvaad Voice Agent status (`BachatSetu--27d62cec-b603`) without exposing `SARVAM_AGENT_KEY`."""
    return get_samvaad_live_settings()


@app.post("/api/samvaad/call-url")
def api_samvaad_mint_call_url(request: Request, interaction_type: str = "call") -> JSONResponse:
    """Mint a single-use `wss://apps.sarvam.ai/...` live session URL for browser callers (`cache-control: no-store`)."""
    _check_rate_limit(_client_ip(request))
    res = mint_samvaad_single_use_call_url(engine, interaction_type=interaction_type)
    return JSONResponse(
        status_code=200 if res.get("ok") else 503,
        content=res,
        headers={"Cache-Control": "no-store"},
    )


@app.post("/api/samvaad/turn")
async def api_samvaad_helpline_turn(req: SamvaadHelplineTurnRequest, request: Request) -> dict[str, Any]:
    """Execute an end-to-end `sarvam-conv-ai-sdk` Voice Agent turn (`SarvamOnStartTool -> SarvamTool -> Bulbul TTS -> SarvamOnEndTool`)."""
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    return await execute_samvaad_helpline_turn(
        engine,
        caller_utterance=req.caller_utterance,
        state=normalize_state_name(req.state),
        pin_code=req.pin_code.strip(),
        language_code=req.language_code if req.language_code in SUPPORTED_LANGUAGES else "hi-IN",
        synthesize_audio=req.synthesize_audio,
        samvaad_org_id=req.samvaad_org_id,
        samvaad_workspace_id=req.samvaad_workspace_id,
        samvaad_app_id=req.samvaad_app_id,
        api_key_override=user_key,
    )


@app.post("/api/samvaad/webhook")
async def api_samvaad_standard_webhook(request: Request) -> JSONResponse:
    """Standard Webhooks HMAC-SHA256 receiver for Sarvam Voice Agents & Managed Agents (`turn.completed`, `turn.requires_action`)."""
    _check_rate_limit(_client_ip(request))
    raw_body = await request.body()
    configured_secret = os.environ.get("SARVAM_WEBHOOK_SECRET", "").strip()
    hdr_secret_hint = request.headers.get("x-test-webhook-secret", "").strip()
    eff_secret = configured_secret or hdr_secret_hint
    if eff_secret:
        ok_sig = verify_standard_webhook_hmac(
            raw_body,
            webhook_id=request.headers.get("webhook-id", ""),
            webhook_timestamp=request.headers.get("webhook-timestamp", ""),
            webhook_signature=request.headers.get("webhook-signature", ""),
            secret=eff_secret,
        )
        if not ok_sig:
            return JSONResponse(status_code=401, content={"ok": False, "error": "Invalid Standard Webhooks HMAC-SHA256 signature."})
    import json as _json

    try:
        ev = _json.loads(raw_body.decode("utf-8") or "{}")
    except Exception:
        ev = {}
    return JSONResponse(
        status_code=200,
        content={
            "ok": True,
            "verified_hmac": bool(eff_secret),
            "event_type": ev.get("type", "turn.completed"),
            "received_id": request.headers.get("webhook-id", ""),
        },
    )


@app.post("/api/cowork/audit")
def api_cowork_household_audit(req: CoworkHouseholdAuditRequest, request: Request) -> dict[str, Any]:
    """Run a monthly prescription & subsidy audit via Sarvam Cowork / Managed Agents (`sarvam-managed-agents` + `cowork/SKILL.md`)."""
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    return run_cowork_household_audit(
        engine,
        items=[it.model_dump() for it in req.items] if req.items else None,
        medicine_query=req.medicine_query,
        state=normalize_state_name(req.state),
        pin_code=req.pin_code.strip(),
        age=req.age,
        electricity_monthly_inr=req.electricity_monthly_inr,
        target_language=req.target_language if req.target_language in SUPPORTED_LANGUAGES else "en-IN",
        api_key_override=user_key,
    )


@app.get("/api/cowork/settings")
def api_cowork_settings() -> dict[str, Any]:
    """Return deployed Indus Cowork Managed Agent (`01MARMSQ2WQA6667NR1NF2X3AQ`), Custom MCP & Skill settings."""
    return get_cowork_live_settings()


@app.post("/api/refill-ledger")
def api_refill_ledger(req: AnalyzeBasketRequest, request: Request) -> dict[str, Any]:
    """Compute carryover-aware 12-month (Jan–Dec 2027) integer pharmacy pack shopping schedule & savings milestones."""
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    res = engine.analyze_basket(
        items=[it.model_dump() for it in req.items] if req.items else None,
        freeform_query=req.freeform_query,
        state=req.state,
        pin_code=req.pin_code,
        age=req.age,
        gender=req.gender,
        electricity_monthly_inr=req.electricity_monthly_inr,
        target_language=req.target_language,
        use_prism=req.use_prism,
        api_key_override=user_key,
    )
    ledger = res.get("refill_ledger_2027") or build_2027_refill_ledger(
        line_items=res.get("line_items") or [],
        totals=res.get("totals"),
        state=res.get("state", "All India"),
        pin_code=res.get("pin_code", ""),
        nearby_kendras=res.get("nearby_kendras"),
    )
    return {"ok": True, "abstained": res.get("abstained", False), "totals": res.get("totals"), "refill_ledger_2027": ledger}


@app.post("/api/export-dossier", response_class=HTMLResponse)
def api_export_offline_dossier(req: AnalyzeBasketRequest, request: Request) -> HTMLResponse:
    """Generate a standalone, offline-viewable & print-ready HTML Family Medicine & 2027 Savings Dossier."""
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    res = engine.analyze_basket(
        items=[it.model_dump() for it in req.items] if req.items else None,
        freeform_query=req.freeform_query,
        state=req.state,
        pin_code=req.pin_code,
        age=req.age,
        gender=req.gender,
        electricity_monthly_inr=req.electricity_monthly_inr,
        target_language=req.target_language,
        use_prism=req.use_prism,
        api_key_override=user_key,
    )
    html_doc = render_offline_family_dossier_html(res)
    return HTMLResponse(
        content=html_doc,
        headers={
            "Content-Disposition": 'attachment; filename="bachatsetu_family_savings_dossier_2027.html"',
            "Cache-Control": "no-store",
        },
    )


@app.get("/api/cowork/skill")
def api_cowork_skill() -> dict[str, Any]:
    """Return the installable Sarvam Cowork Workspace Skill (`cowork/SKILL.md`) and Remote HTTP MCP Connector spec."""
    return {
        "ok": True,
        "skill_name": COWORK_SKILL_NAME,
        "remote_mcp_url": PUBLIC_MCP_URL,
        "mcp_tools": [t["name"] for t in MCP_TOOLS_SCHEMA],
        "skill_markdown": load_cowork_skill_markdown(),
    }


@app.get("/mcp")
def mcp_discovery() -> dict[str, Any]:
    """Human/agent metadata endpoint for the Streamable HTTP MCP server (`POST /mcp` executes JSON-RPC 2.0)."""
    return {
        "ok": True,
        "protocol": "Model Context Protocol (Streamable HTTP JSON-RPC 2.0)",
        "server": "bachatsetu-samyama-mcp",
        "version": app.version,
        "endpoint": PUBLIC_MCP_URL,
        "tools": [t["name"] for t in MCP_TOOLS_SCHEMA],
    }


@app.options("/mcp")
def mcp_cors_preflight() -> Response:
    return Response(
        status_code=204,
        headers={
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, Accept, MCP-Protocol-Version",
        },
    )


@app.post("/mcp")
async def mcp_streamable_http(request: Request):
    """Spec-compliant Remote Streamable HTTP MCP endpoint for Sarvam Cowork & Managed Agents."""
    _check_rate_limit(_client_ip(request))
    payload = await request.json()
    mcp_headers = {
        "Access-Control-Allow-Origin": "*",
        "MCP-Protocol-Version": request.headers.get("mcp-protocol-version", "2025-03-26"),
    }
    if isinstance(payload, list):
        responses = [r for item in payload if (r := handle_mcp_jsonrpc(engine, item)) is not None]
        if not responses:
            return Response(status_code=202, headers=mcp_headers)
        return JSONResponse(status_code=200, content=responses, headers=mcp_headers)
    resp = handle_mcp_jsonrpc(engine, payload)
    if resp is None:
        return Response(status_code=202, headers=mcp_headers)
    return JSONResponse(status_code=200, content=resp, headers=mcp_headers)


@app.post("/api/analyze")
def api_analyze(req: AnalyzeBasketRequest, request: Request) -> dict[str, Any]:
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    items_dicts = [it.model_dump() for it in req.items]
    return engine.analyze_basket(
        items=items_dicts,
        freeform_query=req.freeform_query,
        state=req.state,
        pin_code=req.pin_code,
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
    return JSONResponse(status_code=200, content=res)


@app.post("/api/voice-query")
async def api_voice_query(
    request: Request,
    audio: UploadFile = File(...),
    state: str = Form("All India"),
    pin_code: str = Form(""),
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
        pin_code=pin_code,
        target_language=eff_lang,
        use_prism=True,
        include_doctor_note=True,
        api_key_override=user_key,
    )
    return {"ok": True, "stt": stt, "analysis": analysis}


@app.post("/api/demo-voice-roundtrip")
def api_demo_voice_roundtrip(req: DemoVoiceRoundtripRequest, request: Request) -> dict[str, Any]:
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
    pin_code: str = Form(""),
    target_language: str = Form("en-IN"),
) -> dict[str, Any]:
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

    eff_state = normalize_state_name(state)
    hint_state = normalize_state_name(doc_res.get("state_hint"))
    if eff_state == "All India" and hint_state != "All India":
        eff_state = hint_state

    eff_pin = pin_code or str(doc_res.get("pin_code") or "").strip()

    analysis = engine.analyze_basket(
        items=doc_res.get("items", []),
        state=eff_state,
        pin_code=eff_pin,
        electricity_monthly_inr=float(doc_res.get("electricity_monthly_inr") or 0.0),
        target_language=target_language,
        use_prism=True,
        include_doctor_note=True,
        api_key_override=user_key,
    )
    return {"ok": True, "document_ai": doc_res, "analysis": analysis}


@app.get("/api/eval")
def api_eval() -> dict[str, Any]:
    return {
        "eval_report": engine.get_eval_report(),
        "samyama_graph": engine.samyama_status(),
        "sarvam_telemetry": engine.sarvam.get_telemetry(),
    }


@app.post("/api/dictate-prescription")
async def api_dictate_prescription(
    request: Request,
    audio: UploadFile = File(...),
    state: str = Form("All India"),
    pin_code: str = Form(""),
    language_code: str = Form("en-IN"),
    target_language: str = Form("hi-IN"),
) -> dict[str, Any]:
    """Self-correction-aware spoken prescription extraction via `Sarvam Dictate` (`/v2/dictate`)."""
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio upload.")
    if len(audio_bytes) > 8 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Audio exceeds 8 MB limit.")

    dic = engine.sarvam.dictate_prescription(
        audio_bytes=audio_bytes,
        filename=audio.filename or "rx_dictate.webm",
        content_type=audio.content_type or "audio/webm",
        language_code=language_code,
        api_key_override=user_key,
    )
    if not dic.get("ok"):
        return {"ok": False, "dictate": dic, "error": dic.get("error") or "Sarvam Dictate failed."}

    st_obj = dic.get("structured") or {}
    eff_state = normalize_state_name(st_obj.get("state") or state)
    eff_pin = str(st_obj.get("pin_code") or pin_code or "").strip()
    eff_elec = float(st_obj.get("electricity_monthly_inr") or 0.0)
    struct_items = st_obj.get("items") or []

    analysis = engine.analyze_basket(
        items=struct_items if struct_items else None,
        freeform_query="" if struct_items else dic.get("clean_text", ""),
        state=eff_state,
        pin_code=eff_pin,
        electricity_monthly_inr=eff_elec,
        target_language=target_language,
        use_prism=True,
        include_doctor_note=True,
        api_key_override=user_key,
    )
    return {"ok": True, "dictate": dic, "analysis": analysis}


@app.post("/api/demo-dictate-self-correction")
def api_demo_dictate_self_correction(request: Request, target_language: str = "hi-IN") -> dict[str, Any]:
    """One-click live `Bulbul -> Sarvam Dictate` demo proving retracted spoken dosages ('Telma 20, no sorry, Telma 40') are safely dropped."""
    _check_rate_limit(_client_ip(request))
    user_key = _extract_user_sarvam_key(request)
    disfluent_prompt = (
        "Hello doctor prescription note. Um first write Telma 20, no sorry, Telma 40 thirty tablets every month, "
        "and Glycomet GP 2 thirty tablets, for my father in Delhi PIN code 110001."
    )
    tts = engine.sarvam.synthesize_speech_bulbul(disfluent_prompt, language_code="en-IN", api_key_override=user_key)
    if not tts.get("ok") or not tts.get("audio_base64"):
        return {"ok": False, "error": tts.get("error") or "Could not synthesize demo dictation audio."}

    mp3_bytes = base64.b64decode(tts["audio_base64"])
    dic = engine.sarvam.dictate_prescription(
        audio_bytes=mp3_bytes,
        filename="disfluent_rx_demo.mp3",
        content_type="audio/mpeg",
        language_code="en-IN",
        api_key_override=user_key,
    )
    if not dic.get("ok"):
        return {"ok": False, "dictate": dic, "error": dic.get("error") or "Dictate demo failed."}

    st_obj = dic.get("structured") or {}
    struct_items = st_obj.get("items") or []
    analysis = engine.analyze_basket(
        items=struct_items if struct_items else None,
        freeform_query="" if struct_items else dic.get("clean_text", ""),
        state=normalize_state_name(st_obj.get("state") or "Delhi"),
        pin_code=str(st_obj.get("pin_code") or "110001"),
        target_language=target_language if target_language in SUPPORTED_LANGUAGES else "hi-IN",
        use_prism=True,
        include_doctor_note=True,
        api_key_override=user_key,
    )
    return {
        "ok": True,
        "spoken_raw_prompt": disfluent_prompt,
        "spoken_audio": tts,
        "dictate": dic,
        "analysis": analysis,
    }


@app.post("/api/caregiver-voice-clone")
async def api_caregiver_voice_clone(
    request: Request,
    text: str = Form(...),
    language_code: str = Form("hi-IN"),
    consent_confirmed: bool = Form(False),
    use_sample_caregiver_voice: bool = Form(False),
    ref_audio: UploadFile | None = File(None),
) -> JSONResponse:
    """Stateless consent-gated cross-lingual caregiver voice note via Content Studio (`POST /voices/clone`)."""
    _check_rate_limit(_client_ip(request))
    if not consent_confirmed:
        return JSONResponse(
            status_code=400,
            content={
                "ok": False,
                "error": "Explicit self-voice consent is required. Check the consent confirmation box to proceed.",
            },
        )
    user_key = _extract_user_sarvam_key(request)
    audio_bytes = b""
    fname = "caregiver_ref.mp3"
    ctype = "audio/mpeg"

    if ref_audio is not None:
        audio_bytes = await ref_audio.read()
        fname = ref_audio.filename or "caregiver_ref.webm"
        ctype = ref_audio.content_type or "audio/webm"
        if len(audio_bytes) > 8 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Reference audio exceeds 8 MB limit.")
    elif use_sample_caregiver_voice:
        ref_sample = engine.sarvam.synthesize_speech_bulbul(
            "Hi Amma and Papa, I checked our monthly prescription prices on BachatSetu so we can save safely at our neighbourhood Jan Aushadhi store.",
            language_code="en-IN",
            api_key_override=user_key,
        )
        if ref_sample.get("ok") and ref_sample.get("audio_base64"):
            audio_bytes = base64.b64decode(ref_sample["audio_base64"])

    if not audio_bytes:
        return JSONResponse(status_code=400, content={"ok": False, "error": "Upload/record a 10-15s voice clip or choose sample caregiver demo."})

    res = engine.sarvam.clone_caregiver_voice_summary(
        ref_audio_bytes=audio_bytes,
        filename=fname,
        content_type=ctype,
        text=text,
        language_code=language_code,
        consent_confirmed=consent_confirmed,
        api_key_override=user_key,
    )
    return JSONResponse(status_code=200 if res.get("ok") else 400, content=res)
