"""Sarvam Cowork / Managed Agents (`sarvam-managed-agents`) & Remote Streamable HTTP MCP Integration.

Integrates Product #11 (`Cowork`) across three official Sarvam surfaces:
  1. Live `SarvamManagedAgents` (`https://chat.sarvam.ai`) execution via `AgentSpec` + `@function_tool`
     bindings directly into `BachatSetuGraphEngine` (`Samyama Graph` + `Sarvam Prism`).
  2. Programmatic Cowork Workspace Skill registration (`sma.skills.create` from `cowork/SKILL.md`).
  3. Spec-compliant Remote Streamable HTTP Model Context Protocol server (`POST /mcp`, JSON-RPC 2.0)
     so Sarvam Cowork / Managed Agents (`mcp_server(url="https://bachatsetu.azurewebsites.net/mcp")`
     or OpenAI-compat `{"type": "mcp", "transport": {"type": "http", "server_url": ...}}`) can invoke
     BachatSetu tools remotely over HTTPS.
"""

from __future__ import annotations

from pathlib import Path
import threading
import time
from typing import Any

try:
    from sarvam_managed_agents import (
        AgentSpec,
        SarvamManagedAgents,
        create_skill,
        function_tool,
        mcp_server,
        publish_skill,
    )
except ImportError:  # pragma: no cover
    AgentSpec = None  # type: ignore
    SarvamManagedAgents = None  # type: ignore
    create_skill = None  # type: ignore
    function_tool = None  # type: ignore
    mcp_server = None  # type: ignore
    publish_skill = None  # type: ignore

ROOT_DIR = Path(__file__).resolve().parent.parent
SKILL_MD_PATH = ROOT_DIR / "cowork" / "SKILL.md"
PUBLIC_MCP_URL = "https://bachatsetu.azurewebsites.net/mcp"
COWORK_SKILL_NAME = "bachatsetu-household-savings-auditor"

_SKILL_LOCK = threading.Lock()
_CACHED_SKILL_ID: str | None = None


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
    """Execute a recurring monthly family prescription & subsidy audit via Sarvam Cowork / Managed Agents."""
    t0 = time.perf_counter()
    engine.ensure_loaded()
    api_key = engine.sarvam._resolve_key(api_key_override)

    # Pre-compute the deterministic ground-truth analysis so tools execute in <20ms and fallback is identical.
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
    tool_invocations: list[dict[str, Any]] = []

    if SarvamManagedAgents is not None and AgentSpec is not None and function_tool is not None and api_key:
        try:
            sma = SarvamManagedAgents(api_key=api_key)
            skill_id = ensure_cowork_skill(sma)

            @function_tool
            def verify_medicine_refill_savings(
                prescription_query: str,
                household_state: str = state,
                postal_pin: str = pin_code,
            ) -> dict[str, Any]:
                """Verify exact multi-salt + strength PMBJP Jan Aushadhi medicine prices and safety blocks."""
                res = (
                    base_analysis
                    if (not prescription_query or prescription_query.strip() == (medicine_query or "").strip() or items)
                    else engine.analyze_basket(
                        freeform_query=prescription_query,
                        state=household_state,
                        pin_code=postal_pin,
                        age=age,
                        electricity_monthly_inr=electricity_monthly_inr,
                        target_language=target_language,
                        use_prism=True,
                        api_key_override=api_key_override,
                    )
                )
                line_summaries = []
                for li in res.get("line_items") or []:
                    b = li.get("brand") or {}
                    g = li.get("pmbjp_generic") or {}
                    line_summaries.append(
                        {
                            "input": li.get("input_name"),
                            "status": li.get("status"),
                            "brand_name": b.get("name"),
                            "salt_composition": b.get("salt_composition"),
                            "monthly_units": li.get("monthly_units"),
                            "monthly_brand_inr": li.get("monthly_brand_inr"),
                            "pmbjp_drug_code": g.get("drug_code"),
                            "pmbjp_generic_name": g.get("generic_name"),
                            "monthly_pmbjp_inr": li.get("monthly_pmbjp_inr"),
                            "monthly_savings_inr": li.get("monthly_savings_inr"),
                            "annual_savings_inr": li.get("annual_savings_inr"),
                            "safety_badge": li.get("safety_badge"),
                        }
                    )
                out = {
                    "totals": res.get("totals"),
                    "line_items": line_summaries,
                    "interactions": res.get("interactions") or [],
                }
                tool_invocations.append({"tool": "verify_medicine_refill_savings", "items_verified": len(line_summaries)})
                return out

            @function_tool
            def locate_nearest_janaushadhi_kendras(postal_pin: str = pin_code, household_state: str = state) -> dict[str, Any]:
                """Find official PMBJP Jan Aushadhi Kendra government stores for a 6-digit Indian PIN code."""
                nk = engine.search_nearby_kendras(pin_code=postal_pin, state=household_state, limit=3)
                tool_invocations.append(
                    {"tool": "locate_nearest_janaushadhi_kendras", "pin_code": postal_pin, "matches": len(nk.get("results") or [])}
                )
                return nk

            @function_tool
            def match_state_household_subsidies(
                household_state: str = state,
                senior_age: int = age,
                monthly_power_bill_inr: float = electricity_monthly_inr,
            ) -> dict[str, Any]:
                """Return jurisdiction-locked Central + State myScheme health and rooftop-solar subsidies."""
                subs = base_analysis.get("subsidies") or []
                tool_invocations.append(
                    {"tool": "match_state_household_subsidies", "state": household_state, "matched_schemes": len(subs)}
                )
                return {
                    "state": household_state,
                    "senior_age": senior_age,
                    "monthly_power_bill_inr": monthly_power_bill_inr,
                    "eligible_schemes": subs[:4],
                }

            spec_kwargs: dict[str, Any] = {
                "name": "bachatsetu-cowork-household-auditor",
                "description": "Sarvam Cowork monthly family prescription refill, Kendra store & state subsidy savings auditor.",
                "instructions": (
                    "You are the BachatSetu Cowork Household Savings Auditor. "
                    "Call verify_medicine_refill_savings, locate_nearest_janaushadhi_kendras, and "
                    "match_state_household_subsidies to audit the household's monthly prescription and power bill. "
                    "Report exact Rupee figures from the tools (never invent prices), flag any SAFETY_BLOCKED items "
                    "with Rs. 0 generic savings, list the nearest PMBJK store code + address, and list top eligible "
                    "State/Central schemes in clean markdown bullets."
                ),
                "tools": [
                    verify_medicine_refill_savings,
                    locate_nearest_janaushadhi_kendras,
                    match_state_household_subsidies,
                ],
            }
            if skill_id:
                spec_kwargs["skills"] = [skill_id]

            spec = AgentSpec(**spec_kwargs)
            med_desc = (
                ", ".join(f"{it.get('name')} ({it.get('monthly_units', 30)} units/mo)" for it in items)
                if items
                else (medicine_query or "Glycomet-GP 2 (30 tablets/mo) and Telma 40 (30 tablets/mo)")
            )
            user_prompt = (
                f"Run a monthly family savings audit for: {med_desc}. "
                f"Household location: {state}, PIN {pin_code}, eldest member age {age}, "
                f"monthly electricity bill Rs. {electricity_monthly_inr:.0f}."
            )
            run_res = sma.agents.run(spec, user_prompt)
            engine.sarvam.record_external_call("cowork_agent_calls")
            output_md = getattr(run_res, "output_text", "") or str(getattr(run_res, "final_output", ""))
            if output_md.strip():
                return {
                    "ok": True,
                    "mode": "sarvam_cowork_managed_agent_live",
                    "managed_agents_base_url": sma.base_url,
                    "agent_name": spec.name,
                    "cowork_skill_name": COWORK_SKILL_NAME,
                    "cowork_skill_id": skill_id,
                    "conversation_id": getattr(run_res, "conversation_id", None),
                    "remote_mcp_connector_url": PUBLIC_MCP_URL,
                    "tool_invocations": tool_invocations,
                    "audit_markdown": output_md.strip(),
                    "totals": base_analysis.get("totals"),
                    "wall_ms": round((time.perf_counter() - t0) * 1000.0, 1),
                }
        except Exception as exc:
            fallback_note = f"Live Cowork cloud fallback ({type(exc).__name__}): {exc}"
    else:
        fallback_note = "Offline deterministic Cowork skill execution (no SARVAM_API_KEY)."

    # Deterministic Skill-Guided Audit Report (guaranteed offline/CI resilience)
    totals = base_analysis.get("totals") or {}
    kendras = (base_analysis.get("nearby_kendras") or {}).get("results") or []
    subs = base_analysis.get("subsidies") or []
    bullets = [
        f"### BachatSetu Cowork Monthly Refill & Subsidy Audit ({state} · PIN {pin_code})",
        f"- **Monthly Medicine Spend:** ₹{totals.get('monthly_brand_inr', 0):.2f} → **₹{totals.get('monthly_pmbjp_inr', 0):.2f}** "
        f"(Save **₹{totals.get('annual_medicine_savings_inr', 0):.2f}/year** · `{totals.get('savings_pct', 0)}%` off across "
        f"`{totals.get('verified_match_count', 0)}` salt-verified items; `{totals.get('safety_blocked_count', 0)}` safety-guarded).",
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
        s_names = ", ".join(f"**{s.get('name')}** (`{s.get('state')}`)" for s in subs[:3])
        bullets.append(f"- **Jurisdiction-Locked `myScheme` Subsidies:** {s_names}.")

    return {
        "ok": True,
        "mode": "cowork_skill_deterministic_fallback",
        "note": fallback_note,
        "agent_name": "bachatsetu-cowork-household-auditor",
        "cowork_skill_name": COWORK_SKILL_NAME,
        "cowork_skill_id": _CACHED_SKILL_ID,
        "remote_mcp_connector_url": PUBLIC_MCP_URL,
        "mcp_connector_spec": {
            "type": "mcp",
            "server_label": "bachatsetu",
            "transport": {"type": "http", "server_url": PUBLIC_MCP_URL},
        },
        "tool_invocations": [
            {"tool": "verify_medicine_refill_savings", "items_verified": len(base_analysis.get("line_items") or [])},
            {"tool": "locate_nearest_janaushadhi_kendras", "pin_code": pin_code, "matches": len(kendras)},
            {"tool": "match_state_household_subsidies", "state": state, "matched_schemes": len(subs)},
        ],
        "audit_markdown": "\n".join(bullets),
        "totals": totals,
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
                    "version": "2.4.0",
                },
                "instructions": (
                    "BachatSetu Remote HTTP MCP Connector backed by pure-Rust Samyama Graph + Sarvam Prism. "
                    "Use verify_medicine_basket for salt-exact PMBJP Jan Aushadhi generic verification, "
                    "find_jan_aushadhi_kendras for 22,306 official PIN-indexed government stores, and "
                    "match_household_subsidies for state-locked myScheme health & rooftop-solar benefits."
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
            import json as _json

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": _json.dumps(summary, ensure_ascii=False)}],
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
            import json as _json

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": _json.dumps(nk, ensure_ascii=False)}],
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
            import json as _json

            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": _json.dumps(subs, ensure_ascii=False)}],
                    "structuredContent": subs,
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
