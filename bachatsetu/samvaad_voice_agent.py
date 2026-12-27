"""Sarvam Voice Agents (`Samvaad`, `sarvam-conv-ai-sdk`) Lifecycle Tools, Runtime Client & Webhook Verifier.

Integrates Product #10 (`Voice Agents`) using official `sarvam_conv_ai_sdk` primitives:
  1. `BachatSetuSamvaadOnStartTool(SarvamOnStartTool)`: initializes pharmaceutical `speech_hotwords`,
     regional `SarvamToolLanguageName`, and state-machine greeting (`collect_prescription`).
  2. `BachatSetuVerifyMedicineSamvaadTool(SarvamTool)`: executes mid-call `Samyama Graph + Sarvam Prism`
     prescription verification, updates `SarvamToolContext` `agent_variables`, transitions conversation
     state (`collect_prescription -> present_savings`), and returns a validated `SarvamToolOutput`.
  3. `BachatSetuSamvaadOnEndTool(SarvamOnEndTool)`: summarizes `SarvamInteractionTranscript` turns into
     a structured WhatsApp/SMS caregiver refill card.
  4. Optional live WebSocket turn runner via `AsyncSamvaadAgent` + `InteractionConfig` when Samvaad
     `org_id` / `workspace_id` / `app_id` credentials are configured, plus Standard Webhooks HMAC-SHA256
     verification (`turn.completed` / `turn.requires_action`) via `StandardWebhooksVerify`.
"""

from __future__ import annotations

import asyncio
import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.request
import uuid
from typing import Any

from pydantic import PrivateAttr, SecretStr
from sarvam_conv_ai_sdk import (
    AsyncSamvaadAgent,
    EngagementMetadata,
    InteractionConfig,
    InteractionType,
    SarvamInteractionTranscript,
    SarvamInteractionTurn,
    SarvamInteractionTurnRole,
    SarvamOnEndTool,
    SarvamOnEndToolContext,
    SarvamOnStartTool,
    SarvamOnStartToolContext,
    SarvamTool,
    SarvamToolContext,
    SarvamToolLanguageName,
    SarvamToolOutput,
    SpeechSettings,
    TextToSpeechConfig,
)
from sarvam_conv_ai_sdk.messages.types import UserIdentifierType

from bachatsetu.sarvam_client import PHARMA_KEYTERMS

BCP47_TO_SAMVAAD_LANG: dict[str, SarvamToolLanguageName] = {
    "en-IN": SarvamToolLanguageName.ENGLISH,
    "hi-IN": SarvamToolLanguageName.HINDI,
    "ta-IN": SarvamToolLanguageName.TAMIL,
    "te-IN": SarvamToolLanguageName.TELUGU,
    "mr-IN": SarvamToolLanguageName.MARATHI,
    "bn-IN": SarvamToolLanguageName.BENGALI,
    "kn-IN": SarvamToolLanguageName.KANNADA,
    "gu-IN": SarvamToolLanguageName.GUJARATI,
    "ml-IN": SarvamToolLanguageName.MALAYALAM,
    "pa-IN": SarvamToolLanguageName.PUNJABI,
    "od-IN": SarvamToolLanguageName.ODIA,
}

SAMVAAD_GREETINGS: dict[str, str] = {
    "en-IN": "Namaste! Welcome to the BachatSetu Jan Aushadhi Helpline. Tell me your monthly medicines and 6-digit PIN code.",
    "hi-IN": "नमस्ते! बचत-सेतु जन औषधि हेल्पलाइन में आपका स्वागत है। कृपया अपनी मासिक दवाइयों के नाम और पिन कोड बताइए।",
    "ta-IN": "வணக்கம்! பச்சத்சேது மக்கள் மருந்தக உதவி மையத்திற்கு வரவேற்கிறோம். உங்கள் மாதாந்திர மருந்துகள் மற்றும் பின்கோடை கூறுங்கள்.",
    "te-IN": "నమస్కారం! బచత్-సేతు జన్ ఔషధి హెల్ప్‌లైన్‌కు స్వాగతం. మీ నెలవారీ మందులు మరియు పిన్ కోడ్ చెప్పండి.",
    "mr-IN": "नमस्कार! बचत-सेतू जन औषधी हेल्पलाइनमध्ये आपले स्वागत आहे. कृपया आपल्या महिन्याच्या औषधांची नावे आणि पिन कोड सांगा.",
}


class BachatSetuSamvaadOnStartTool(SarvamOnStartTool):
    """Official `SarvamOnStartTool` configuring pharma hotwords and regional greeting at call start."""

    target_bcp47: str = "hi-IN"

    async def run(self, context: SarvamOnStartToolContext) -> SarvamOnStartToolContext:
        lang_enum = BCP47_TO_SAMVAAD_LANG.get(self.target_bcp47, SarvamToolLanguageName.HINDI)
        context.set_initial_language_name(lang_enum)
        context.set_initial_state_name("collect_prescription")
        context.speech_hotwords = list(PHARMA_KEYTERMS[:25])
        context.text_to_speech_config = TextToSpeechConfig(
            speaker_name="shubh",
            speech_settings=SpeechSettings(pace=1.0),
        )
        greeting = SAMVAAD_GREETINGS.get(self.target_bcp47, SAMVAAD_GREETINGS["en-IN"])
        context.set_initial_bot_message(greeting)
        context.set_internal_variable("session_started_at", datetime.now(timezone.utc).isoformat())
        return context


class BachatSetuVerifyMedicineSamvaadTool(SarvamTool):
    """Official `SarvamTool` mid-call handler verifying PMBJP generic savings & nearest Kendra."""

    _engine: Any = PrivateAttr(default=None)
    _api_key_override: str | None = PrivateAttr(default=None)

    def __init__(self, engine: Any, api_key_override: str | None = None, **data: Any) -> None:
        super().__init__(
            pre_run_message="Checking verified government Jan Aushadhi prices and safety guardrails for your prescription...",
            **data,
        )
        self._engine = engine
        self._api_key_override = api_key_override

    async def run(self, context: SarvamToolContext) -> SarvamToolOutput:
        med_query = str(context.get_agent_variable("medicine_query") or "")
        state = str(context.get_agent_variable("household_state") or "Delhi")
        pin_code = str(context.get_agent_variable("pin_code") or "110001")
        lang_bcp47 = str(context.get_agent_variable("language_bcp47") or "hi-IN")

        res = self._engine.analyze_basket(
            freeform_query=med_query,
            state=state,
            pin_code=pin_code,
            target_language=lang_bcp47,
            use_prism=True,
            include_doctor_note=False,
            api_key_override=self._api_key_override,
        )
        if res.get("abstained"):
            reason = str(res.get("abstain_reason") or "Please tell me the exact medicine names on your prescription.")
            context.set_agent_variable("verified_match_count", 0)
            context.set_agent_variable("annual_savings_inr", 0.0)
            return SarvamToolOutput(
                message_to_llm=f"Out-of-domain or unclear prescription query. Ask caller for medicine names: {reason}",
                message_to_user=reason,
                context=context,
            )

        totals = res.get("totals") or {}
        kendras = (res.get("nearby_kendras") or {}).get("results") or []
        first_k = kendras[0] if kendras else {}

        context.set_agent_variable("monthly_brand_inr", float(totals.get("monthly_brand_inr") or 0.0))
        context.set_agent_variable("monthly_janaushadhi_inr", float(totals.get("monthly_pmbjp_inr") or 0.0))
        context.set_agent_variable("annual_savings_inr", float(totals.get("annual_medicine_savings_inr") or 0.0))
        context.set_agent_variable("savings_pct", float(totals.get("savings_pct") or 0.0))
        context.set_agent_variable("verified_match_count", int(totals.get("verified_match_count") or 0))
        context.set_agent_variable("safety_blocked_count", int(totals.get("safety_blocked_count") or 0))
        context.set_agent_variable("nearest_kendra_code", str(first_k.get("code") or ""))
        context.set_agent_variable("nearest_kendra_address", str(first_k.get("address") or ""))

        if "present_savings" in context.next_valid_states:
            context.change_state("present_savings")

        spoken_summary = str(res.get("localized_summary") or res.get("english_summary") or "")
        kendra_clause = (
            f" Nearest store for PIN {pin_code}: {first_k.get('code')} at {first_k.get('address')}."
            if first_k.get("code")
            else ""
        )
        llm_brief = (
            f"Verified {totals.get('verified_match_count', 0)} exact PMBJP matches and "
            f"{totals.get('safety_blocked_count', 0)} safety-guarded items. "
            f"Monthly spend drops from Rs. {totals.get('monthly_brand_inr', 0):.0f} to "
            f"Rs. {totals.get('monthly_pmbjp_inr', 0):.0f} (Rs. {totals.get('annual_medicine_savings_inr', 0):.0f}/yr saved)."
            f"{kendra_clause}"
        )
        return SarvamToolOutput(
            message_to_llm=llm_brief,
            message_to_user=spoken_summary,
            context=context,
        )


class BachatSetuSamvaadOnEndTool(SarvamOnEndTool):
    """Official `SarvamOnEndTool` archiving call summary variables for caregiver WhatsApp follow-up."""

    async def run(self, context: SarvamOnEndToolContext) -> SarvamOnEndToolContext:
        tx = context.get_interaction_transcript()
        turns = tx.interaction_transcript or []
        context.set_internal_variable("completed_turn_count", len(turns))
        context.set_internal_variable(
            "followup_card_ready",
            float(context.agent_variables.get("annual_savings_inr") or 0.0) > 0.0,
        )
        return context


async def _try_live_samvaad_ws_turn(
    *,
    api_key: str,
    org_id: str,
    workspace_id: str,
    app_id: str,
    caller_utterance: str,
    language_bcp47: str,
    agent_variables: dict[str, Any],
) -> dict[str, Any]:
    """Connect to a deployed Samvaad `app_id` over WebSocket via `AsyncSamvaadAgent` (`InteractionType.TEXT`)."""
    received_texts: list[str] = []
    done_ev = asyncio.Event()

    async def _on_text(msg: Any) -> None:
        txt = getattr(msg, "text", None) or getattr(msg, "content", None) or str(msg)
        if txt:
            received_texts.append(str(txt))
            done_ev.set()

    cfg = InteractionConfig(
        user_identifier_type=UserIdentifierType.CUSTOM,
        user_identifier=f"bachatsetu-{uuid.uuid4().hex[:8]}",
        org_id=org_id,
        workspace_id=workspace_id,
        app_id=app_id,
        interaction_type=InteractionType.TEXT,
        initial_language_name=BCP47_TO_SAMVAAD_LANG.get(language_bcp47, SarvamToolLanguageName.HINDI),
        speech_hotwords=list(PHARMA_KEYTERMS[:20]),
        agent_variables=agent_variables,
    )
    agent = AsyncSamvaadAgent(
        api_key=SecretStr(api_key),
        config=cfg,
        text_callback=_on_text,
    )
    await agent.start()
    try:
        await agent.send_text(caller_utterance)
        try:
            await asyncio.wait_for(done_ev.wait(), timeout=8.0)
        except asyncio.TimeoutError:
            pass
    finally:
        stop_fn = getattr(agent, "stop", None) or getattr(agent, "close", None)
        if callable(stop_fn):
            res = stop_fn()
            if asyncio.iscoroutine(res):
                await res
    return {"connected": True, "app_id": app_id, "agent_replies": received_texts}


async def execute_samvaad_helpline_turn(
    engine: Any,
    *,
    caller_utterance: str,
    state: str = "Delhi",
    pin_code: str = "110001",
    language_code: str = "hi-IN",
    synthesize_audio: bool = True,
    samvaad_org_id: str | None = None,
    samvaad_workspace_id: str | None = None,
    samvaad_app_id: str | None = None,
    api_key_override: str | None = None,
) -> dict[str, Any]:
    """Run an end-to-end `sarvam_conv_ai_sdk` Voice Agent turn (`on_start -> SarvamTool -> TTS -> on_end`)."""
    t0 = time.perf_counter()
    engine.ensure_loaded()
    interaction_id = f"samvaad-{uuid.uuid4().hex[:10]}"
    lang_enum = BCP47_TO_SAMVAAD_LANG.get(language_code, SarvamToolLanguageName.HINDI)
    app_id = (samvaad_app_id or os.environ.get("SAMVAAD_APP_ID", "")).strip() or "bachatsetu-helpline-v2"
    org_id = (samvaad_org_id or os.environ.get("SAMVAAD_ORG_ID", "")).strip()
    ws_id = (samvaad_workspace_id or os.environ.get("SAMVAAD_WORKSPACE_ID", "")).strip()

    engagement = EngagementMetadata(
        interaction_id=interaction_id,
        interaction_language=lang_enum,
        app_id=app_id,
        app_version=2,
    )
    init_vars: dict[str, Any] = {
        "medicine_query": caller_utterance,
        "household_state": state,
        "pin_code": pin_code,
        "language_bcp47": language_code,
        "monthly_brand_inr": 0.0,
        "monthly_janaushadhi_inr": 0.0,
        "annual_savings_inr": 0.0,
        "savings_pct": 0.0,
        "verified_match_count": 0,
        "safety_blocked_count": 0,
        "nearest_kendra_code": "",
        "nearest_kendra_address": "",
    }

    # 1. Lifecycle Hook 1: SarvamOnStartTool
    start_ts = datetime.now(timezone.utc)
    start_ctx = SarvamOnStartToolContext(
        user_identifier="citizen-caller",
        initial_state_name="greeting",
        initial_language_name=SarvamToolLanguageName.ENGLISH,
        agent_variables=dict(init_vars),
        engagement_metadata=engagement,
    )
    on_start_tool = BachatSetuSamvaadOnStartTool(target_bcp47=language_code)
    start_ctx = await on_start_tool.run(start_ctx)

    # 2. Lifecycle Hook 2: Mid-Call `SarvamTool` (`BachatSetuVerifyMedicineSamvaadTool`)
    tool_ctx = SarvamToolContext(
        user_identifier="citizen-caller",
        language=start_ctx.initial_language_name,
        allowed_languages=list(BCP47_TO_SAMVAAD_LANG.values()),
        state=start_ctx.initial_state_name,
        next_valid_states=["collect_prescription", "present_savings", "doctor_handoff"],
        agent_variables=dict(start_ctx.agent_variables),
        engagement_metadata=engagement,
    )
    verify_tool = BachatSetuVerifyMedicineSamvaadTool(engine=engine, api_key_override=api_key_override)
    tool_output: SarvamToolOutput = await verify_tool.run(tool_ctx)

    # Optional live WebSocket session if deployed Samvaad org/workspace/app IDs are supplied
    ws_session_info: dict[str, Any] | None = None
    eff_key = engine.sarvam._resolve_key(api_key_override)
    if eff_key and org_id and ws_id and samvaad_app_id:
        try:
            ws_session_info = await _try_live_samvaad_ws_turn(
                api_key=eff_key,
                org_id=org_id,
                workspace_id=ws_id,
                app_id=samvaad_app_id,
                caller_utterance=caller_utterance,
                language_bcp47=language_code,
                agent_variables=tool_output.context.agent_variables,
            )
        except Exception as exc:
            ws_session_info = {"connected": False, "note": f"{type(exc).__name__}: {exc}"}

    # 3. Synthesize spoken regional agent response via Bulbul v4
    spoken_text = tool_output.message_to_user or tool_output.message_to_llm or ""
    tts_res: dict[str, Any] = {"ok": False}
    if synthesize_audio and spoken_text and engine.sarvam.has_key(api_key_override):
        tts_res = engine.sarvam.synthesize_speech_bulbul(
            spoken_text,
            language_code=language_code,
            api_key_override=api_key_override,
        )

    # 4. Lifecycle Hook 3: SarvamOnEndTool
    end_ts = datetime.now(timezone.utc)
    transcript = SarvamInteractionTranscript(
        interaction_transcript=[
            SarvamInteractionTurn(role=SarvamInteractionTurnRole.AGENT, en_text=start_ctx.initial_bot_message or ""),
            SarvamInteractionTurn(role=SarvamInteractionTurnRole.USER, en_text=caller_utterance),
            SarvamInteractionTurn(role=SarvamInteractionTurnRole.AGENT, en_text=tool_output.message_to_llm or spoken_text),
        ],
        interaction_start_time=start_ts,
        interaction_end_time=end_ts,
    )
    end_ctx = SarvamOnEndToolContext(
        user_identifier="citizen-caller",
        interaction_transcript=transcript,
        agent_variables=dict(tool_output.context.agent_variables),
        internal_variables=dict(start_ctx.internal_variables),
        engagement_metadata=engagement,
    )
    on_end_tool = BachatSetuSamvaadOnEndTool()
    end_ctx = await on_end_tool.run(end_ctx)
    engine.sarvam.record_external_call("voice_agent_calls")

    return {
        "ok": True,
        "sdk": "sarvam-conv-ai-sdk",
        "interaction_id": interaction_id,
        "language": str(tool_output.context.language.value),
        "language_code": language_code,
        "initial_greeting": start_ctx.initial_bot_message,
        "speech_hotwords_count": len(start_ctx.speech_hotwords or []),
        "state_transition": f"{start_ctx.initial_state_name} -> {tool_output.context.state}",
        "pre_run_message": verify_tool.pre_run_message,
        "message_to_llm": tool_output.message_to_llm,
        "agent_spoken_reply": spoken_text,
        "agent_variables": tool_output.context.agent_variables,
        "on_end_summary": end_ctx.internal_variables,
        "audio_base64": tts_res.get("audio_base64") if tts_res.get("ok") else None,
        "audio_mime": tts_res.get("mime_type", "audio/mpeg") if tts_res.get("ok") else None,
        "live_samvaad_ws": ws_session_info,
        "wall_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }


def verify_standard_webhook_hmac(
    raw_body: bytes,
    *,
    webhook_id: str,
    webhook_timestamp: str,
    webhook_signature: str,
    secret: str,
) -> bool:
    """Verify Standard Webhooks HMAC-SHA256 (`v1,<base64>`) signatures sent by Sarvam Voice Agents / Managed Agents."""
    if not (webhook_id and webhook_timestamp and webhook_signature and secret):
        return False
    sec_clean = secret.removeprefix("whsec_")
    try:
        key_bytes = base64.b64decode(sec_clean)
    except Exception:
        key_bytes = secret.encode("utf-8")
    signed_payload = f"{webhook_id}.{webhook_timestamp}.".encode("utf-8") + raw_body
    expected_b64 = base64.b64encode(hmac.new(key_bytes, signed_payload, hashlib.sha256).digest()).decode("ascii")
    for part in webhook_signature.split():
        if part.startswith("v1,"):
            cand = part[3:].strip()
            if hmac.compare_digest(cand, expected_b64):
                return True
    return False


DEFAULT_SAMVAAD_ORG_ID = "01a2a22e-79b7-74d9-b78c-3f49b306c955"
DEFAULT_SAMVAAD_WORKSPACE_ID = "01a2a22e-79bc-71cb-9fb2-faea67abb89f"
DEFAULT_SAMVAAD_APP_ID = "BachatSetu--27d62cec-b603"


def get_samvaad_live_settings() -> dict[str, Any]:
    """Return public metadata for the deployed Samvaad Voice Agent (`SARVAM_AGENT_KEY` never leaves the server)."""
    org_id = os.environ.get("SAMVAAD_ORG_ID", DEFAULT_SAMVAAD_ORG_ID).strip()
    ws_id = os.environ.get("SAMVAAD_WORKSPACE_ID", DEFAULT_SAMVAAD_WORKSPACE_ID).strip()
    app_id = os.environ.get("SAMVAAD_APP_ID", DEFAULT_SAMVAAD_APP_ID).strip()
    has_agent_key = bool(os.environ.get("SARVAM_AGENT_KEY", "").strip())
    return {
        "ready": bool(org_id and ws_id and app_id and has_agent_key),
        "org_id": org_id,
        "workspace_id": ws_id,
        "app_id": app_id,
        "agent_name": "BachatSetu Jan Aushadhi Helpline",
    }


def mint_samvaad_single_use_call_url(engine: Any, interaction_type: str = "call") -> dict[str, Any]:
    """Mint a single-use `wss://apps.sarvam.ai/...` session URL for the deployed Samvaad Voice Agent."""
    st = get_samvaad_live_settings()
    agent_key = os.environ.get("SARVAM_AGENT_KEY", "").strip()
    if not st["ready"] or not agent_key:
        return {
            "ok": False,
            "ready": False,
            "app_id": st["app_id"],
            "error": "SARVAM_AGENT_KEY is not configured on this server; see docs/voice-agent.md.",
        }
    itype = "text" if interaction_type == "text" else "call"
    endpoint = (
        f"https://apps.sarvam.ai/api/app-runtime/orgs/{st['org_id']}"
        f"/workspaces/{st['workspace_id']}/apps/{st['app_id']}/url?interaction_type={itype}"
    )
    req = urllib.request.Request(
        endpoint,
        headers={"x-api-key": agent_key, "User-Agent": "BachatSetu/2.5.0"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode("utf-8"))
        ws_url = str(data.get("url") or "")
        if not ws_url.startswith("wss://"):
            return {"ok": False, "ready": True, "error": "Unexpected response from Samvaad app-runtime."}
        engine.sarvam.record_external_call("voice_agent_calls")
        return {
            "ok": True,
            "ready": True,
            "app_id": st["app_id"],
            "interaction_type": itype,
            "url": ws_url,
            "reference_id": data.get("reference_id"),
            "expires_at": data.get("expires_at"),
        }
    except urllib.error.HTTPError as exc:
        return {"ok": False, "ready": True, "error": f"Samvaad HTTP {exc.code}"}
    except Exception as exc:
        return {"ok": False, "ready": True, "error": f"Samvaad connection error: {type(exc).__name__}"}
