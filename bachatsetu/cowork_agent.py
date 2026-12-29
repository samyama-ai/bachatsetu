"""Sarvam Cowork (`Managed Agents` & Remote Streamable HTTP MCP) Integration for BachatSetu v2.6.

Integrates Product #11 (`Cowork`) across four official Sarvam surfaces:
  1. Deployed persistent Cowork Managed Agent `bachatsetu-cowork-household-auditor`
     (`Agent ID: 01MARMSQ2WQA6667NR1NF2X3AQ`, `version=5` live on `https://chat.sarvam.ai`) invoked via
     `SarvamManagedAgents` sessions (`sma.agents.sessions.create` + `sma.agents.sessions.turns.stream`).
  2. Direct `MANAGED_AGENTS_URL` REST session & streaming turn client (`POST /v1/conversations` +
     `POST /v1/responses` with `Authorization: Bearer <SARVAM_API_KEY>` and `x-panja-origin: managed_agents`).
  3. Published Cowork Workspace Skill (`Skill ID: 01MARMSPJEPC7P598JYDPWYXNG` from `cowork/SKILL.md`).
  4. Registered Custom Remote Streamable HTTP Model Context Protocol server (`MCP App ID: 01MATSA0E74357CPV6TC5N4DMS`,
     `POST https://bachatsetu.azurewebsites.net/mcp`, JSON-RPC 2.0) exposing 4 read-only clinical & civic tools:
     `verify_medicine_basket`, `find_jan_aushadhi_kendras`, `match_household_subsidies`, and
     `plan_annual_refill_ledger`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import threading
import time
import urllib.request
import uuid
from typing import Any

from bachatsetu.refill_ledger import build_2027_refill_ledger

try:
    from sarvam_managed_agents import (
        MANAGED_AGENTS_BASE_URL,
        AgentSpec,
        SarvamManagedAgents,
        connect_mcp_server,
        create_skill,
        mcp_server,
        publish_skill,
    )
except ImportError:  # pragma: no cover
    MANAGED_AGENTS_BASE_URL = "https://chat.sarvam.ai"
    AgentSpec = None  # type: ignore
    SarvamManagedAgents = None  # type: ignore
    connect_mcp_server = None  # type: ignore
    create_skill = None  # type: ignore
    mcp_server = None  # type: ignore
    publish_skill = None  # type: ignore

ROOT_DIR = Path(__file__).resolve().parent.parent
SKILL_MD_PATH = ROOT_DIR / "cowork" / "SKILL.md"
MANAGED_AGENTS_URL = os.environ.get("SARVAM_MANAGED_AGENTS_URL", MANAGED_AGENTS_BASE_URL or "https://chat.sarvam.ai").rstrip("/")
PUBLIC_MCP_URL = os.environ.get("BACHATSETU_PUBLIC_MCP_URL", "https://bachatsetu.azurewebsites.net/mcp")
COWORK_AGENT_NAME = "bachatsetu-cowork-household-auditor"
COWORK_SKILL_NAME = "bachatsetu-household-savings-auditor"
DEPLOYED_COWORK_AGENT_ID = os.environ.get("SARVAM_COWORK_AGENT_ID", "01MARMSQ2WQA6667NR1NF2X3AQ").strip()
DEPLOYED_COWORK_MCP_ID = os.environ.get("SARVAM_COWORK_MCP_ID", "01MATSA0E74357CPV6TC5N4DMS").strip()
DEPLOYED_COWORK_SKILL_ID = os.environ.get("SARVAM_COWORK_SKILL_ID", "01MARMSPJEPC7P598JYDPWYXNG").strip()

_SKILL_LOCK = threading.Lock()
_CACHED_SKILL_ID: str | None = DEPLOYED_COWORK_SKILL_ID or None


def get_cowork_live_settings() -> dict[str, Any]:
    """Return public metadata for the deployed Indus Cowork Managed Agent, Custom MCP App & Workspace Skill."""
    return {
        "ok": True,
        "ready": bool(DEPLOYED_COWORK_AGENT_ID),
        "managed_agents_url": MANAGED_AGENTS_URL,
        "agent_id": DEPLOYED_COWORK_AGENT_ID,
        "agent_name": COWORK_AGENT_NAME,
        "mcp_app_id": DEPLOYED_COWORK_MCP_ID,
        "remote_mcp_url": PUBLIC_MCP_URL,
        "skill_id": DEPLOYED_COWORK_SKILL_ID,
        "skill_name": COWORK_SKILL_NAME,
        "mcp_tools": [t["name"] for t in MCP_TOOLS_SCHEMA],
    }


def load_cowork_skill_markdown() -> str:
    if SKILL_MD_PATH.exists():
        return SKILL_MD_PATH.read_text(encoding="utf-8")
    return "Audit Indian medicine prescriptions and state subsidies safely using BachatSetu tools."


def ensure_cowork_skill(sma: Any) -> str | None:
    """Idempotently find or create & workspace-publish the BachatSetu Skill in Sarvam Cowork."""
    global _CACHED_SKILL_ID
    with _SKILL_LOCK:
        if _CACHED_SKILL_ID:
            return _CACHED_SKILL_ID
        try:
            page = sma.skills.list()
            items = getattr(page, "items", None) or getattr(page, "data", None) or list(page)
            for sk in items:
                if getattr(sk, "name", "") == COWORK_SKILL_NAME:
                    _CACHED_SKILL_ID = str(getattr(sk, "id", ""))
                    return _CACHED_SKILL_ID
        except Exception:
            pass
        try:
            body = load_cowork_skill_markdown()
            if create_skill is not None:
                sk_info = create_skill(
                    COWORK_SKILL_NAME,
                    body,
                    description=(
                        "Audit Indian household medicine prescriptions against 2,052 official PMBJP Jan Aushadhi "
                        "generics, 22,306 PIN-code Kendra stores, and 4,693 state-locked myScheme subsidies."
                    ),
                    client=sma,
                )
                sid = str(getattr(sk_info, "id", "")) or None
                if sid and publish_skill is not None:
                    try:
                        publish_skill(sid, scope="workspace", client=sma)
                    except Exception:
                        pass
                _CACHED_SKILL_ID = sid
                return _CACHED_SKILL_ID
        except Exception:
            return None
        return None


def sync_deployed_cowork_agent_spec(api_key: str) -> dict[str, Any]:
    """Idempotently deploy/update the persistent Indus Cowork Agent bound strictly to Remote HTTP `/mcp` + Skill."""
    if SarvamManagedAgents is None or AgentSpec is None or mcp_server is None:
        return {"ok": False, "error": "sarvam-managed-agents SDK is not installed."}
    sma = SarvamManagedAgents(api_key=api_key, base_url=MANAGED_AGENTS_URL)
    skill_id = ensure_cowork_skill(sma) or DEPLOYED_COWORK_SKILL_ID
    spec = AgentSpec(
        name=COWORK_AGENT_NAME,
        description="Sarvam Cowork monthly family prescription refill, PMBJP Jan Aushadhi Kendra store & state subsidy savings auditor.",
        instructions=(
            "You are the BachatSetu Cowork Household Savings Auditor for Indian families. "
            "Always call the remote BachatSetu MCP tools (verify_medicine_basket, find_jan_aushadhi_kendras, "
            "match_household_subsidies, and plan_annual_refill_ledger when asked for an annual schedule) to verify "
            "exact multi-salt + strength PMBJP Jan Aushadhi generic medicine prices, nearest official PMBJK store "
            "codes by 6-digit PIN, and state-locked myScheme subsidies. Report exact Rupee figures returned by the "
            "MCP tools (never invent prices), keep SAFETY_BLOCKED items at Rs. 0 generic savings, list the nearest "
            "PMBJK store code + address, and summarize top eligible schemes in clean markdown."
        ),
        mcp_servers=[mcp_server(url=PUBLIC_MCP_URL, name="bachatsetu")],
        skills=[skill_id] if skill_id else None,
    )
    applied = sma.agents.apply(spec, publish_bindings=True)
    return {
        "ok": True,
        "agent_id": getattr(applied, "agent_id", DEPLOYED_COWORK_AGENT_ID),
        "version": getattr(applied, "version", None),
        "skill_id": skill_id,
    }


def run_cowork_direct_rest_turn(
    *,
    api_key: str,
    user_prompt: str,
    agent_id: str = DEPLOYED_COWORK_AGENT_ID,
    timeout_sec: float = 28.0,
) -> dict[str, Any]:
    """Invoke the deployed Sarvam Cowork Managed Agent directly over `/v1/conversations` + `/v1/responses`."""
    headers_json = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "x-panja-origin": "managed_agents",
    }
    conv_req = urllib.request.Request(
        f"{MANAGED_AGENTS_URL}/v1/conversations",
        data=json.dumps({"agent_id": agent_id}).encode("utf-8"),
        headers=headers_json,
        method="POST",
    )
    with urllib.request.urlopen(conv_req, timeout=12.0) as resp:
        conv_data = json.loads(resp.read().decode("utf-8"))
    conversation_id = str(conv_data.get("id") or conv_data.get("conversation_id") or "")
    if not conversation_id:
        raise RuntimeError("Empty conversation_id from Cowork /v1/conversations")

    headers_sse = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "x-panja-origin": "managed_agents",
    }
    turn_body = {
        "conversation_id": conversation_id,
        "agent_id": agent_id,
        "message": {
            "id": str(uuid.uuid4()),
            "role": "user",
            "parts": [{"type": "text", "text": user_prompt}],
        },
    }
    resp_req = urllib.request.Request(
        f"{MANAGED_AGENTS_URL}/v1/responses",
        data=json.dumps(turn_body).encode("utf-8"),
        headers=headers_sse,
        method="POST",
    )
    texts: list[str] = []
    tool_calls: list[dict[str, Any]] = []
    seen_call_ids: set[str] = set()
    with urllib.request.urlopen(resp_req, timeout=timeout_sec) as stream_resp:
        for raw_line in stream_resp:
            line = raw_line.decode("utf-8", errors="ignore").strip()
            if not line.startswith("data:"):
                continue
            payload_str = line[5:].strip()
            if not payload_str or payload_str == "[DONE]":
                continue
            try:
                ev = json.loads(payload_str)
            except Exception:
                continue
            et = ev.get("type", "")
            if et == "text-delta" and isinstance(ev.get("delta"), str):
                texts.append(ev["delta"])
            elif et in ("tool-input-start", "tool-input-available"):
                cid = str(ev.get("toolCallId") or "")
                tname = str(ev.get("toolName") or "")
                if tname and cid not in seen_call_ids:
                    seen_call_ids.add(cid)
                    tool_calls.append({"tool": tname, "transport": "remote_http_mcp" if "bachatsetu" in tname else "cowork_skill"})
    return {
        "conversation_id": conversation_id,
        "output_text": "".join(texts).strip(),
        "tool_invocations": tool_calls,
    }


def run_cowork_household_audit(
    engine: Any,
    *,
    medicine_query: str = "",
    items: list[dict[str, Any]] | None = None,
    state: str = "Delhi",
    pin_code: str = "110001",
    age: int = 72,
    electricity_monthly_inr: float = 2400.0,
    target_language: str = "en-IN",
    api_key_override: str | None = None,
) -> dict[str, Any]:
    """Execute a recurring monthly family prescription & subsidy audit via deployed Sarvam Cowork Agent."""
    t0 = time.perf_counter()
    engine.ensure_loaded()
    api_key = engine.sarvam._resolve_key(api_key_override)

    # Pre-compute deterministic ground-truth analysis + 2027 carryover-aware refill ledger in <20ms.
    base_analysis = engine.analyze_basket(
        items=items if items else None,
        freeform_query="" if items else (medicine_query or "Glycomet-GP 2 30 tablets and Telma 40 30 tablets"),
        state=state,
        pin_code=pin_code,
        age=age,
        electricity_monthly_inr=electricity_monthly_inr,
        target_language=target_language,
        use_prism=True,
        include_doctor_note=False,
        api_key_override=api_key_override,
    )
    ledger_2027 = base_analysis.get("refill_ledger_2027") or build_2027_refill_ledger(
        line_items=base_analysis.get("line_items") or [],
        totals=base_analysis.get("totals"),
        state=base_analysis.get("state", state),
        pin_code=base_analysis.get("pin_code", pin_code),
        nearby_kendras=base_analysis.get("nearby_kendras"),
    )

    med_desc = (
        ", ".join(f"{it.get('name')} ({it.get('monthly_units', 30)} units/mo)" for it in items)
        if items
        else (medicine_query or "Glycomet-GP 2 (30 tablets/mo) and Telma 40 (30 tablets/mo)")
    )
    user_prompt = (
        f"Run a concise monthly family savings audit for: {med_desc}. "
        f"Household location: {state}, PIN {pin_code}, eldest member age {age}, "
        f"monthly electricity bill Rs. {electricity_monthly_inr:.0f}."
    )

    fallback_note = "Offline deterministic Cowork skill execution (no SARVAM_API_KEY)."
    if api_key and DEPLOYED_COWORK_AGENT_ID:
        # Path A: Official sarvam-managed-agents SDK session stream against deployed persistent Cowork Agent
        if SarvamManagedAgents is not None:
            try:
                sma = SarvamManagedAgents(api_key=api_key, base_url=MANAGED_AGENTS_URL)
                sess = sma.agents.sessions.create(
                    agent_id=DEPLOYED_COWORK_AGENT_ID,
                    extra_headers={"x-panja-origin": "managed_agents"},
                )
                cid = str(getattr(sess, "id", None) or getattr(sess, "conversation_id", ""))
                texts: list[str] = []
                tool_invocations: list[dict[str, Any]] = []
                seen_call_ids: set[str] = set()
                for ev in sma.agents.sessions.turns.stream(
                    id=cid,
                    agent_id=DEPLOYED_COWORK_AGENT_ID,
                    input=user_prompt,
                    extra_headers={"x-panja-origin": "managed_agents"},
                ):
                    d = ev if isinstance(ev, dict) else (ev.model_dump() if hasattr(ev, "model_dump") else vars(ev))
                    raw = d.get("raw") or d
                    etype = str(raw.get("type", type(ev).__name__))
                    if etype == "text-delta" and isinstance(raw.get("delta"), str):
                        texts.append(raw["delta"])
                    elif hasattr(ev, "delta") and isinstance(getattr(ev, "delta", None), str) and "Reasoning" not in type(ev).__name__:
                        texts.append(ev.delta)
                    elif etype in ("tool-input-start", "tool-input-available"):
                        tcid = str(raw.get("toolCallId") or "")
                        tname = str(raw.get("toolName") or "")
                        if tname and tcid not in seen_call_ids:
                            seen_call_ids.add(tcid)
                            tool_invocations.append(
                                {
                                    "tool": tname,
                                    "transport": "remote_http_mcp" if "bachatsetu" in tname else "cowork_skill",
                                }
                            )
                output_md = "".join(texts).strip()
                if output_md:
                    engine.sarvam.record_external_call("cowork_agent_calls")
                    return {
                        "ok": True,
                        "mode": "sarvam_cowork_deployed_agent_live",
                        "managed_agents_base_url": MANAGED_AGENTS_URL,
                        "agent_id": DEPLOYED_COWORK_AGENT_ID,
                        "agent_name": COWORK_AGENT_NAME,
                        "cowork_mcp_id": DEPLOYED_COWORK_MCP_ID,
                        "cowork_skill_name": COWORK_SKILL_NAME,
                        "cowork_skill_id": DEPLOYED_COWORK_SKILL_ID,
                        "conversation_id": cid,
                        "remote_mcp_connector_url": PUBLIC_MCP_URL,
                        "tool_invocations": tool_invocations,
                        "audit_markdown": output_md,
                        "totals": base_analysis.get("totals"),
                        "refill_ledger_2027": ledger_2027,
                        "wall_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                    }
            except Exception as exc_sdk:
                fallback_note = f"SDK stream fallback ({type(exc_sdk).__name__}): {exc_sdk}"

        # Path B: Direct REST /v1/conversations + /v1/responses against deployed Cowork Agent
        try:
            rest_out = run_cowork_direct_rest_turn(
                api_key=api_key,
                user_prompt=user_prompt,
                agent_id=DEPLOYED_COWORK_AGENT_ID,
            )
            if rest_out["output_text"]:
                engine.sarvam.record_external_call("cowork_agent_calls")
                return {
                    "ok": True,
                    "mode": "sarvam_cowork_direct_rest_live",
                    "managed_agents_base_url": MANAGED_AGENTS_URL,
                    "agent_id": DEPLOYED_COWORK_AGENT_ID,
                    "agent_name": COWORK_AGENT_NAME,
                    "cowork_mcp_id": DEPLOYED_COWORK_MCP_ID,
                    "cowork_skill_name": COWORK_SKILL_NAME,
                    "cowork_skill_id": DEPLOYED_COWORK_SKILL_ID,
                    "conversation_id": rest_out["conversation_id"],
                    "remote_mcp_connector_url": PUBLIC_MCP_URL,
                    "tool_invocations": rest_out["tool_invocations"],
                    "audit_markdown": rest_out["output_text"],
                    "totals": base_analysis.get("totals"),
                    "refill_ledger_2027": ledger_2027,
                    "wall_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                }
        except Exception as exc_rest:
            fallback_note = f"Live Cowork cloud fallback ({type(exc_rest).__name__}): {exc_rest}"

    # Path C: Deterministic Skill-Guided Audit Report (guaranteed offline / CI resilience)
    totals = base_analysis.get("totals") or {}
    kendras = (base_analysis.get("nearby_kendras") or {}).get("results") or []
    subs = base_analysis.get("subsidies") or []
    ms = ledger_2027.get("milestones") or {}
    bullets = [
        f"### BachatSetu Cowork Monthly Refill & 2027 Resolution Audit ({state} · PIN {pin_code})",
        f"- **Monthly Medicine Spend:** ₹{totals.get('monthly_brand_inr', 0):.2f} → **₹{totals.get('monthly_pmbjp_inr', 0):.2f}** "
        f"(Save **₹{totals.get('annual_medicine_savings_inr', 0):.2f}/year** · `{totals.get('savings_pct', 0)}%` off across "
        f"`{totals.get('verified_match_count', 0)}` salt-verified items; `{totals.get('safety_blocked_count', 0)}` safety-guarded).",
        f"- **2027 Pack-Exact Refill Milestones:** Q1 `₹{ms.get('q1_cumulative_saved_inr', 0):.2f}` → "
        f"Q2 `₹{ms.get('q2_cumulative_saved_inr', 0):.2f}` → Year-1 `₹{ms.get('year1_pack_exact_saved_inr', 0):.2f}` "
        f"(5-Year Total: **₹{ms.get('five_year_projected_saved_inr', 0):.2f}**).",
    ]
    for li in base_analysis.get("line_items") or []:
        b = li.get("brand") or {}
        g = li.get("pmbjp_generic") or {}
        if li.get("status") == "EXACT_VERIFIED":
            bullets.append(
                f"  - ✓ **{b.get('name')}** (`{b.get('salt_composition')}`) → **PMBJP #{g.get('drug_code')} {g.get('generic_name')}**: "
                f"₹{li.get('monthly_brand_inr', 0):.2f}/mo → ₹{li.get('monthly_pmbjp_inr', 0):.2f}/mo (Save ₹{li.get('annual_savings_inr', 0):.2f}/yr)."
            )
        else:
            bullets.append(
                f"  - 🛡️ **{b.get('name') or li.get('input_name')}**: `{li.get('safety_badge')}` — keep prescribed brand (`₹0` generic savings counted)."
            )
    if kendras:
        k0 = kendras[0]
        bullets.append(
            f"- **Nearest Official PMBJP Kendra:** `{k0.get('code')}` — {k0.get('address')}, {k0.get('district')} `{k0.get('pin')}`."
        )
    if subs:
        s_names = ", ".join(f"**{s.get('name')}** (`{s.get('jurisdiction') or s.get('state')}`)" for s in subs[:3])
        bullets.append(f"- **Jurisdiction-Locked `myScheme` Subsidies:** {s_names}.")

    return {
        "ok": True,
        "mode": "cowork_skill_deterministic_fallback",
        "note": fallback_note,
        "managed_agents_base_url": MANAGED_AGENTS_URL,
        "agent_id": DEPLOYED_COWORK_AGENT_ID,
        "agent_name": COWORK_AGENT_NAME,
        "cowork_mcp_id": DEPLOYED_COWORK_MCP_ID,
        "cowork_skill_name": COWORK_SKILL_NAME,
        "cowork_skill_id": DEPLOYED_COWORK_SKILL_ID,
        "remote_mcp_connector_url": PUBLIC_MCP_URL,
        "mcp_connector_spec": {
            "type": "mcp",
            "server_label": "bachatsetu",
            "transport": {"type": "http", "server_url": PUBLIC_MCP_URL},
        },
        "tool_invocations": [
            {"tool": "verify_medicine_basket", "items_verified": len(base_analysis.get("line_items") or [])},
            {"tool": "find_jan_aushadhi_kendras", "pin_code": pin_code, "matches": len(kendras)},
            {"tool": "match_household_subsidies", "state": state, "matched_schemes": len(subs)},
            {"tool": "plan_annual_refill_ledger", "year": 2027, "months": 12},
        ],
        "audit_markdown": "\n".join(bullets),
        "totals": totals,
        "refill_ledger_2027": ledger_2027,
        "wall_ms": round((time.perf_counter() - t0) * 1000.0, 1),
    }


MCP_TOOLS_SCHEMA: list[dict[str, Any]] = [
    {
        "name": "verify_medicine_basket",
        "title": "Verify Indian Medicine Basket & PMBJP Generic Savings",
        "description": (
            "Verify exact multi-salt + strength + dosage-form PMBJP Jan Aushadhi generic medicine equivalents, "
            "Sarvam Prism clinical safety gates, per-unit Rupee savings, nearby PIN-code Kendras, and state subsidies."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "medicine_query": {
                    "type": "string",
                    "description": "Freeform prescription or medicine names with monthly quantities (e.g., 'Glycomet-GP 2 30 tablets, Telma 40 30 tablets').",
                },
                "state": {"type": "string", "description": "Indian State or UT name (e.g., 'Delhi', 'Tamil Nadu', 'Maharashtra').", "default": "Delhi"},
                "pin_code": {"type": "string", "description": "6-digit Indian postal PIN code for nearest Kendra lookup.", "default": "110001"},
                "electricity_monthly_inr": {"type": "number", "description": "Optional monthly household power bill in INR.", "default": 0},
                "language_code": {"type": "string", "description": "Target summary language code (e.g., 'en-IN', 'hi-IN', 'ta-IN').", "default": "en-IN"},
            },
            "required": ["medicine_query"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "find_jan_aushadhi_kendras",
        "title": "Find Nearest Official PMBJP Jan Aushadhi Kendra Stores",
        "description": "Locate official Government of India PMBJP Jan Aushadhi Kendra pharmacies across 22,306 stores by 6-digit PIN code or State/city.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "pin_code": {"type": "string", "description": "6-digit Indian PIN code (e.g., '600004', '110001', '500001').", "default": ""},
                "state": {"type": "string", "description": "State or UT filter.", "default": "All India"},
                "query": {"type": "string", "description": "Optional district, locality, or street keyword.", "default": ""},
                "limit": {"type": "integer", "description": "Max stores to return (1-15).", "default": 5},
            },
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "match_household_subsidies",
        "title": "Match State-Locked Household Health & Solar Subsidies",
        "description": "Discover hard jurisdiction-locked Central and State myScheme health insurance, senior citizen, and PM Surya Ghar rooftop solar subsidies (0 cross-state leaks).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "state": {"type": "string", "description": "Exact Indian State or UT.", "default": "Delhi"},
                "age": {"type": "integer", "description": "Age of eldest household member.", "default": 70},
                "electricity_monthly_inr": {"type": "number", "description": "Monthly household electricity bill in INR.", "default": 2400},
            },
            "required": ["state"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "plan_annual_refill_ledger",
        "title": "12-Month Carryover-Aware Chronic Refill & 2027 Resolution Savings Ledger",
        "description": (
            "Generate a month-by-month (Jan–Dec 2027) carryover-aware integer pharmacy pack shopping schedule, "
            "quarterly savings milestones, and nearest PMBJP Kendra pickup checklist (counting Rs. 0 on safety-blocked items)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "medicine_query": {
                    "type": "string",
                    "description": "Freeform chronic prescription with monthly quantities (e.g., 'Glycomet-GP 2 30 tablets, Telma 40 30 tablets, Ecosprin 75 30 tablets').",
                },
                "state": {"type": "string", "description": "Indian State or UT.", "default": "Delhi"},
                "pin_code": {"type": "string", "description": "6-digit Indian PIN code.", "default": "110001"},
                "electricity_monthly_inr": {"type": "number", "description": "Optional monthly household electricity bill in INR.", "default": 0},
            },
            "required": ["medicine_query"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": "compare_family_member_prescriptions",
        "title": "Multi-Member Indian Household Prescription & Subsidy Breakdown",
        "description": (
            "Audit prescriptions across multiple family members (e.g., Father, Mother, Grandparent, Child) under one "
            "household budget, returning per-member verified Jan Aushadhi Rupee savings and clinical safety blocks."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "members": {
                    "type": "array",
                    "description": "List of family members and their monthly prescription items.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "member": {"type": "string", "description": "Family member label (e.g., 'Father (72)', 'Mother (68)', 'Child (6)')."},
                            "medicine_name": {"type": "string", "description": "Prescribed Indian brand or generic salt name."},
                            "monthly_units": {"type": "number", "description": "Units consumed per month.", "default": 30},
                        },
                        "required": ["member", "medicine_name"],
                        "additionalProperties": False,
                    },
                },
                "state": {"type": "string", "description": "Indian State or UT.", "default": "Delhi"},
                "pin_code": {"type": "string", "description": "6-digit Indian PIN code.", "default": "110001"},
                "electricity_monthly_inr": {"type": "number", "description": "Optional monthly household electricity bill in INR.", "default": 0},
            },
            "required": ["members"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
]


def handle_mcp_jsonrpc(engine: Any, payload: dict[str, Any]) -> dict[str, Any] | None:
    """Handle Model Context Protocol (Streamable HTTP JSON-RPC 2.0) requests for Sarvam Cowork / Managed Agents."""
    engine.ensure_loaded()
    method = str(payload.get("method") or "")
    req_id = payload.get("id")
    params = payload.get("params") or {}

    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}
    if method == "initialize":
        client_proto = str(params.get("protocolVersion") or "2025-03-26")
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": client_proto,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {
                    "name": "bachatsetu-samyama-mcp",
                    "version": "2.7.0",
                },
                "instructions": (
                    "BachatSetu Remote HTTP MCP Connector backed by pure-Rust Samyama Graph + Sarvam Prism. "
                    "Use verify_medicine_basket for salt-exact PMBJP Jan Aushadhi generic verification, "
                    "find_jan_aushadhi_kendras for 22,306 official PIN-indexed government stores, "
                    "match_household_subsidies for state-locked myScheme health & rooftop-solar benefits, and "
                    "plan_annual_refill_ledger for a 12-month carryover-aware pack shopping & savings ledger."
                ),
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS_SCHEMA}}
    if method == "tools/call":
        tname = str(params.get("name") or "")
        args = params.get("arguments") or {}
        if tname == "verify_medicine_basket":
            res = engine.analyze_basket(
                freeform_query=str(args.get("medicine_query") or ""),
                state=str(args.get("state") or "Delhi"),
                pin_code=str(args.get("pin_code") or ""),
                electricity_monthly_inr=float(args.get("electricity_monthly_inr") or 0.0),
                target_language=str(args.get("language_code") or "en-IN"),
                use_prism=True,
            )
            summary = {
                "abstained": res.get("abstained", False),
                "state": res.get("state"),
                "pin_code": res.get("pin_code"),
                "totals": res.get("totals"),
                "summary": res.get("localized_summary") or res.get("english_summary"),
                "nearest_kendras": ((res.get("nearby_kendras") or {}).get("results") or [])[:3],
                "top_subsidies": (res.get("subsidies") or [])[:3],
                "line_items": [
                    {
                        "input_name": li.get("input_name"),
                        "status": li.get("status"),
                        "safety_badge": li.get("safety_badge"),
                        "brand": (li.get("brand") or {}).get("name"),
                        "salt_composition": (li.get("brand") or {}).get("salt_composition"),
                        "pmbjp_generic": li.get("pmbjp_generic"),
                        "monthly_brand_inr": li.get("monthly_brand_inr"),
                        "monthly_pmbjp_inr": li.get("monthly_pmbjp_inr"),
                        "annual_savings_inr": li.get("annual_savings_inr"),
                    }
                    for li in (res.get("line_items") or [])
                ],
            }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(summary, ensure_ascii=False)}],
                    "structuredContent": summary,
                    "isError": False,
                },
            }
        if tname == "find_jan_aushadhi_kendras":
            nk = engine.search_nearby_kendras(
                pin_code=str(args.get("pin_code") or ""),
                state=str(args.get("state") or "All India"),
                district_or_query=str(args.get("query") or ""),
                limit=min(15, max(1, int(args.get("limit") or 5))),
            )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(nk, ensure_ascii=False)}],
                    "structuredContent": nk,
                    "isError": False,
                },
            }
        if tname == "match_household_subsidies":
            res = engine.analyze_basket(
                items=[],
                freeform_query="Dolo 650 10 tablets",
                state=str(args.get("state") or "Delhi"),
                age=int(args.get("age") or 70),
                electricity_monthly_inr=float(args.get("electricity_monthly_inr") or 2400.0),
                use_prism=False,
            )
            subs = {"state": res.get("state"), "subsidies": res.get("subsidies") or []}
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(subs, ensure_ascii=False)}],
                    "structuredContent": subs,
                    "isError": False,
                },
            }
        if tname == "plan_annual_refill_ledger":
            res = engine.analyze_basket(
                freeform_query=str(args.get("medicine_query") or ""),
                state=str(args.get("state") or "Delhi"),
                pin_code=str(args.get("pin_code") or "110001"),
                electricity_monthly_inr=float(args.get("electricity_monthly_inr") or 0.0),
                use_prism=True,
            )
            ledger = res.get("refill_ledger_2027") or build_2027_refill_ledger(
                line_items=res.get("line_items") or [],
                totals=res.get("totals"),
                state=res.get("state", "Delhi"),
                pin_code=res.get("pin_code", "110001"),
                nearby_kendras=res.get("nearby_kendras"),
            )
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(ledger, ensure_ascii=False)}],
                    "structuredContent": ledger,
                    "isError": False,
                },
            }
        if tname == "compare_family_member_prescriptions":
            raw_members = args.get("members") or []
            items_in = [
                {
                    "name": str(m.get("medicine_name") or ""),
                    "monthly_units": float(m.get("monthly_units") or 30.0),
                    "member": str(m.get("member") or "Family"),
                }
                for m in raw_members
                if m.get("medicine_name")
            ]
            res = engine.analyze_basket(
                items=items_in,
                state=str(args.get("state") or "Delhi"),
                pin_code=str(args.get("pin_code") or "110001"),
                electricity_monthly_inr=float(args.get("electricity_monthly_inr") or 0.0),
                use_prism=True,
            )
            payload_out = {
                "state": res.get("state"),
                "pin_code": res.get("pin_code"),
                "totals": res.get("totals"),
                "family_members_breakdown": res.get("family_members_breakdown") or [],
                "nearest_kendras": ((res.get("nearby_kendras") or {}).get("results") or [])[:2],
            }
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(payload_out, ensure_ascii=False)}],
                    "structuredContent": payload_out,
                    "isError": False,
                },
            }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Unknown MCP tool: {tname}"},
        }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Unsupported MCP JSON-RPC method: {method}"},
    }
