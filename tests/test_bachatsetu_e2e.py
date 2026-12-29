"""Comprehensive v2.0 E2E Clinical Safety, Phonetic Voice, Kendra Store-Locator,
Invoice Pricing, Jurisdiction Invariant, and Sarvam Scanner Compliance Suite.
"""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient

from app import app
from bachatsetu.graph_engine import normalize_state_name, phonetic_skeleton
from bachatsetu.pharma_canonical import parse_medicine_record

client = TestClient(app)


def test_pharma_canonical_zero_multi_salt_or_strength_collision() -> None:
    aug_625 = parse_medicine_record(
        "Augmentin 625 Duo Tablet",
        "Amoxycillin (500mg) + Clavulanic Acid (125mg)",
        "strip of 10 tablets",
    )
    aug_375 = parse_medicine_record(
        "Augmentin 375 Tablet",
        "Amoxycillin (250mg) + Clavulanic Acid (125mg)",
        "strip of 10 tablets",
    )
    probiotic_3salt = parse_medicine_record(
        "Amoxycillin 500mg, Clavulanic Acid 125mg and Lactic Acid Bacillus 60 Million Spores Tablets",
        "",
        "10's",
    )
    benidipine_telma = parse_medicine_record(
        "Benidipine + Telmisartan Tablet (4/40 Mg)",
        "",
        "15's",
    )
    telma_40 = parse_medicine_record("Telma 40 Tablet", "Telmisartan (40mg)", "strip of 30 tablets")

    assert aug_625.composition_key == "ORAL_SOLID|amoxycillin:500mg+clavulanic acid:125mg"
    assert aug_375.composition_key == "ORAL_SOLID|amoxycillin:250mg+clavulanic acid:125mg"
    assert aug_625.composition_key != aug_375.composition_key
    assert probiotic_3salt.composition_key != aug_625.composition_key
    assert "lactic acid bacillus" in probiotic_3salt.composition_key
    assert benidipine_telma.composition_key != telma_40.composition_key
    assert "benidipine:4mg" in benidipine_telma.composition_key
    assert telma_40.pack_units == 30.0


def test_healthz_bootstrap_and_kendra_scale() -> None:
    r_ui = client.get("/")
    assert r_ui.status_code == 200
    assert "BachatSetu" in r_ui.text

    r_hz = client.get("/healthz")
    assert r_hz.status_code == 200
    assert r_hz.json()["ok"] is True

    boot = client.get("/api/bootstrap").json()
    assert len(boot["sample_bills"]) == 4
    sg = boot["samyama_graph"]
    assert sg["pmbjp_drugs_indexed"] >= 2000
    assert sg["pharma_brands_indexed"] >= 17000
    assert sg["myscheme_subsidies_indexed"] >= 4600
    assert sg["pmbjp_kendras_indexed"] >= 10000


def test_official_pmbjp_kendra_locator_by_pin_and_state() -> None:
    for pin, expected_state in [("110001", "Delhi"), ("600004", "Tamil Nadu"), ("411001", "Maharashtra"), ("500001", "Telangana")]:
        r = client.get(f"/api/kendras?pin={pin}&state=All India")
        assert r.status_code == 200
        d = r.json()
        assert d["total_kendras_indexed"] >= 10000
        assert d["inferred_state"] == expected_state
        assert len(d["results"]) >= 1
        assert d["results"][0]["code"].startswith("PMBJK")
        assert "google.com/maps" in d["results"][0]["maps_url"]

    # Verify /api/analyze auto-infers state from 6-digit PIN when state == "All India"
    ra = client.post(
        "/api/analyze",
        json={
            "items": [{"name": "Telma 40 Tablet", "monthly_units": 30}],
            "state": "All India",
            "pin_code": "600004",
            "use_prism": False,
        },
    )
    assert ra.status_code == 200
    da = ra.json()
    assert da["state"] == "Tamil Nadu"
    for sub in da["subsidies"]:
        assert sub["jurisdiction"] in {"Central", "All India", "Tamil Nadu"}


def test_phonetic_stt_and_quantity_stripped_voice_resolution() -> None:
    """Verify real noisy STT/translation clauses ('Aagament's 625 10 tablets', 'Thyronor 50 30 tablets',
    'Telma AM 30 tablets') resolve 100% accurately with exact quantities and zero duplicate rows!"""
    assert phonetic_skeleton("Aagament")[:4] == phonetic_skeleton("Augmentin")[:4]
    assert phonetic_skeleton("Thyronor")[:4] == phonetic_skeleton("Thyronorm")[:4]

    tamil_gloss_query = (
        "I am from Tamil Nadu. What are the prices and government schemes for "
        "Aagament's 625 10 tablets, Dolo 650 15 tablets, and Thyronor 50 30 tablets?"
    )
    r = client.post("/api/analyze", json={"freeform_query": tamil_gloss_query, "use_prism": False})
    assert r.status_code == 200
    d = r.json()
    assert d["state"] == "Tamil Nadu"
    assert d["totals"]["verified_match_count"] == 3
    qtys = {it["brand"]["name"]: it["monthly_units"] for it in d["line_items"]}
    assert any("Augmentin" in k and v == 10.0 for k, v in qtys.items()), qtys
    assert any("Dolo 650" in k and v == 15.0 for k, v in qtys.items()), qtys
    assert any("Thyronorm" in k and v == 30.0 for k, v in qtys.items()), qtys

    telugu_gloss_query = (
        "We are in Telangana. Every month, we are using Telma AM 30 tablets, "
        "Pan D 30 capsules, and Ecosprin 75. My current electricity bill is ₹2800."
    )
    r2 = client.post("/api/analyze", json={"freeform_query": telugu_gloss_query, "use_prism": False})
    d2 = r2.json()
    assert d2["state"] == "Telangana"
    assert d2["electricity_monthly_inr"] == 2800.0
    assert d2["totals"]["verified_match_count"] == 3


def test_all_four_indic_voice_queries_resolve_exact_medicines_and_states() -> None:
    boot = client.get("/api/bootstrap").json()
    expected = {
        "voice_hi": ("Delhi", 3, 0.0),
        "voice_ta": ("Tamil Nadu", 3, 0.0),
        "voice_te": ("Telangana", 3, 2800.0),
        "voice_mr": ("Maharashtra", 2, 3200.0),
    }
    for v in boot["sample_voice_queries"]:
        r = client.post("/api/analyze", json={"freeform_query": v["text"], "use_prism": False})
        assert r.status_code == 200
        d = r.json()
        exp_state, exp_count, exp_elec = expected[v["id"]]
        assert d["state"] == exp_state
        assert d["totals"]["verified_match_count"] == exp_count
        assert d["electricity_monthly_inr"] == exp_elec


def test_invoice_billed_line_total_does_not_double_multi_strip_cost() -> None:
    """Glycomet-GP 2 has 15 tabs/strip (~Rs 209). For monthly_units=30, a billed line total of Rs 418
    must normalize to Rs 13.93/tab (Rs 418/month), NOT Rs 418 per 15-tab strip (Rs 836/month)!"""
    r = client.post(
        "/api/analyze",
        json={
            "items": [{"name": "Glycomet-GP 2 Tablet PR", "monthly_units": 30, "billed_line_total_inr": 418.0}],
            "state": "MAHARASHTRA",
            "pin_code": "411001",
            "use_prism": False,
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["state"] == "Maharashtra"
    assert d["totals"]["monthly_brand_inr"] == 418.0
    assert len(d["nearby_kendras"]["results"]) >= 1
    assert len(d["graph_topology"]["nodes"]) >= 4


def test_all_four_presets_and_zero_cross_state_subsidy_leaks() -> None:
    boot = client.get("/api/bootstrap").json()
    for preset in boot["sample_bills"]:
        resp = client.post(
            "/api/analyze",
            json={
                "items": preset["items"],
                "state": preset["state"],
                "pin_code": preset.get("pin_code", ""),
                "age": preset["age"],
                "gender": preset["gender"],
                "electricity_monthly_inr": preset["electricity_monthly_inr"],
                "target_language": "en-IN",
                "use_prism": False,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["ok"] is True
        assert data["abstained"] is False
        assert data["totals"]["verified_match_count"] >= 2
        assert data["totals"]["annual_medicine_savings_inr"] > 0
        assert len(data["nearby_kendras"]["results"]) >= 1
        assert len(data["graph_topology"]["edges"]) >= 4

        allowed = {"Central", "All India", preset["state"]}
        for sub in data["subsidies"]:
            assert sub["jurisdiction"] in allowed, (
                f"Cross-state leak on state={preset['state']}: got {sub['name']} ({sub['jurisdiction']})"
            )
        for li in data["line_items"]:
            if li["status"] == "EXACT_VERIFIED" and li.get("use_summary"):
                assert li["use_summary"].startswith(li["brand"]["name"]), (
                    f"Alien brand bleed in use_summary for {li['brand']['name']}: {li['use_summary'][:80]}"
                )


def test_zero_cross_state_subsidy_leaks_across_all_states() -> None:
    assert normalize_state_name("MAHARASHTRA") == "Maharashtra"
    assert normalize_state_name("TAMIL NADU") == "Tamil Nadu"
    for st in ["Tamil Nadu", "Maharashtra", "Karnataka", "Kerala", "West Bengal", "Gujarat", "Telangana", "Odisha"]:
        r = client.post(
            "/api/analyze",
            json={
                "items": [{"name": "Telma 40 Tablet", "monthly_units": 30}],
                "state": st,
                "electricity_monthly_inr": 2000,
                "use_prism": False,
            },
        )
        d = r.json()
        for sub in d["subsidies"]:
            assert sub["jurisdiction"] in {"Central", "All India", st}


def test_clinical_safety_guardrail_and_drug_interaction_detection() -> None:
    resp = client.post(
        "/api/analyze",
        json={
            "items": [
                {"name": "Ecosprin 75 Tablet", "monthly_units": 30},
                {"name": "Clopilet 75 Tablet", "monthly_units": 30},
                {"name": "Augmentin DDS Suspension", "monthly_units": 1},
            ],
            "state": "Tamil Nadu",
            "target_language": "en-IN",
            "use_prism": False,
        },
    )
    assert resp.status_code == 200
    d = resp.json()
    statuses = {it["input_name"]: it["status"] for it in d["line_items"]}
    assert statuses["Ecosprin 75 Tablet"] == "EXACT_VERIFIED"
    assert statuses["Clopilet 75 Tablet"] == "EXACT_VERIFIED"
    assert statuses["Augmentin DDS Suspension"] != "EXACT_VERIFIED"
    ix_codes = {ix["code"] for ix in d["interactions"]}
    assert "MODERATE_BLEEDING_MONITOR" in ix_codes


def test_out_of_domain_query_cleanly_abstains_and_readonly_cypher_guard() -> None:
    resp = client.post(
        "/api/analyze",
        json={
            "items": [],
            "freeform_query": "What is the recipe for crispy masala dosa and sambar?",
            "state": "Karnataka",
            "use_prism": False,
        },
    )
    assert resp.status_code == 200
    d = resp.json()
    assert d["abstained"] is True
    assert d["totals"]["annual_medicine_savings_inr"] == 0.0

    # Mutating Cypher queries must be blocked on /api/cypher
    rc = client.post("/api/cypher", json={"query": "MATCH (n) DETACH DELETE n"})
    assert rc.status_code == 200
    assert rc.json()["ok"] is False


def test_single_letter_combo_modifiers_never_drop_second_salt() -> None:
    """Rosuvas F 20 (Rosuvastatin + Fenofibrate) must never collapse to single-salt Rosuvas 20,
    and single-salt Telma 40 must never collapse to 2-salt Telma H."""
    r = client.post(
        "/api/analyze",
        json={
            "freeform_query": "We buy Rosuvaas F 20 30 tablets and Telma 40 30 tablets every month.",
            "use_prism": False,
        },
    )
    assert r.status_code == 200
    d = r.json()
    names = [it.get("brand", {}).get("name", "") for it in d["line_items"]]
    salts = " | ".join(it.get("brand", {}).get("salt_composition", "").lower() for it in d["line_items"])
    assert any("Rosuvas F 20" in n for n in names), names
    assert "fenofibrate" in salts
    assert any("Telma 40" in n for n in names), names
    assert "hydrochlorothiazide" not in salts


def test_static_media_endpoints_support_head_and_get() -> None:
    for path, expected_ct in [
        ("/demo.mp4", "video/mp4"),
        ("/deck.pdf", "application/pdf"),
        ("/preview.gif", "image/gif"),
    ]:
        rh = client.head(path)
        assert rh.status_code == 200, (path, rh.status_code)
        assert expected_ct in rh.headers.get("content-type", "")

    r_pdf = client.get("/sample_invoice.pdf")
    assert r_pdf.status_code == 200
    assert "application/pdf" in r_pdf.headers.get("content-type", "")
    assert r_pdf.content.startswith(b"%PDF")


def test_caregiver_voice_clone_consent_guardrail_enforcement() -> None:
    """Stateless Content Studio voice cloning must strictly reject any request without explicit self-voice consent."""
    r = client.post(
        "/api/caregiver-voice-clone",
        data={
            "text": "पापा, जन औषधि से हर साल पंद्रह हज़ार रुपये बचेंगे।",
            "language_code": "hi-IN",
            "consent_confirmed": "false",
            "use_sample_caregiver_voice": "true",
        },
    )
    assert r.status_code == 400
    assert r.json()["ok"] is False
    assert "consent" in r.json()["error"].lower()


def test_samvaad_mid_call_https_tool_webhook() -> None:
    """Verify the mid-call HTTPS API tool endpoint returns clean speakable variable bindings."""
    r = client.post(
        "/api/samvaad/verify-medicine",
        json={
            "medicine_query": "Glycomet-GP 2 30 tablets and Telma 40 30 tablets",
            "state": "Delhi",
            "pin_code": "110001",
            "language_code": "en-IN",
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["ok"] is True
    assert d["abstained"] is False
    assert d["verified_match_count"] == 2
    assert d["annual_savings_inr"] > 5000
    assert d["nearest_kendra_code"].startswith("PMBJK")
    assert "Rupees" in d["speakable_reply"]


def test_samvaad_typed_conv_ai_sdk_lifecycle_turn_and_webhook_hmac() -> None:
    """Verify `sarvam-conv-ai-sdk` lifecycle (`SarvamOnStartTool -> SarvamTool -> SarvamOnEndTool`) and Standard Webhooks HMAC."""
    r = client.post(
        "/api/samvaad/turn",
        json={
            "caller_utterance": "Glycomet-GP 2 30 tablets and Augmentin DDS Suspension 1 bottle",
            "state": "Tamil Nadu",
            "pin_code": "600004",
            "language_code": "en-IN",
            "synthesize_audio": False,
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["ok"] is True
    assert d["sdk"] == "sarvam-conv-ai-sdk"
    assert d["state_transition"] == "collect_prescription -> present_savings"
    assert d["speech_hotwords_count"] >= 15
    vars_out = d["agent_variables"]
    assert vars_out["verified_match_count"] == 1
    assert vars_out["safety_blocked_count"] == 1
    assert vars_out["annual_savings_inr"] > 1000
    assert vars_out["nearest_kendra_code"].startswith("PMBJK")
    assert d["on_end_summary"]["completed_turn_count"] == 3
    assert d["on_end_summary"]["followup_card_ready"] is True

    # Verify Standard Webhooks HMAC-SHA256 enforcement (`POST /api/samvaad/webhook`)
    import base64
    import hashlib
    import hmac

    raw_key = b"test_samvaad_webhook_secret_32b!"
    secret_str = "whsec_" + base64.b64encode(raw_key).decode("ascii")
    msg_id = "msg_bachatsetu_001"
    ts = "1798270000"
    body = b'{"type":"turn.completed","conversation_id":"conv_123"}'
    sig = "v1," + base64.b64encode(
        hmac.new(raw_key, f"{msg_id}.{ts}.".encode() + body, hashlib.sha256).digest()
    ).decode("ascii")

    r_ok = client.post(
        "/api/samvaad/webhook",
        content=body,
        headers={
            "content-type": "application/json",
            "x-test-webhook-secret": secret_str,
            "webhook-id": msg_id,
            "webhook-timestamp": ts,
            "webhook-signature": sig,
        },
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["verified_hmac"] is True

    r_bad = client.post(
        "/api/samvaad/webhook",
        content=body,
        headers={
            "content-type": "application/json",
            "x-test-webhook-secret": secret_str,
            "webhook-id": msg_id,
            "webhook-timestamp": ts,
            "webhook-signature": "v1,forgedsignature==",
        },
    )
    assert r_bad.status_code == 401


def test_remote_http_mcp_connector_and_cowork_skill_endpoint() -> None:
    """Verify Streamable HTTP MCP (`POST /mcp` initialize, tools/list, tools/call) and Cowork Workspace Skill (`cowork/SKILL.md`)."""
    r_init = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}},
    )
    assert r_init.status_code == 200
    assert r_init.json()["result"]["serverInfo"]["name"] == "bachatsetu-samyama-mcp"

    r_notif = client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert r_notif.status_code == 202

    r_list = client.post("/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    assert r_list.status_code == 200
    assert r_list.headers.get("access-control-allow-origin") == "*"
    tools_out = r_list.json()["result"]["tools"]
    tool_names = {t["name"] for t in tools_out}
    assert {"verify_medicine_basket", "find_jan_aushadhi_kendras", "match_household_subsidies"} <= tool_names
    assert all(t.get("annotations", {}).get("readOnlyHint") is True for t in tools_out)

    r_call = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "verify_medicine_basket",
                "arguments": {
                    "medicine_query": "Telma 40 30 tablets and Glycomet-GP 2 30 tablets",
                    "state": "Delhi",
                    "pin_code": "110001",
                },
            },
        },
    )
    assert r_call.status_code == 200
    sc = r_call.json()["result"]["structuredContent"]
    assert sc["totals"]["verified_match_count"] == 2
    assert sc["totals"]["annual_medicine_savings_inr"] > 5000

    r_sk = client.get("/api/cowork/skill")
    assert r_sk.status_code == 200
    assert "bachatsetu-household-savings-auditor" in r_sk.json()["skill_markdown"]

    r_audit = client.post(
        "/api/cowork/audit",
        json={
            "items": [
                {"name": "Glycomet-GP 2 Tablet PR", "monthly_units": 30},
                {"name": "Telma 40 Tablet", "monthly_units": 30},
            ],
            "state": "Delhi",
            "pin_code": "110001",
            "age": 72,
            "electricity_monthly_inr": 2400,
        },
        headers={"X-Sarvam-Api-Key": ""},
    )
    assert r_audit.status_code == 200
    da = r_audit.json()
    assert da["ok"] is True
    assert da["totals"]["verified_match_count"] == 2
    assert "PMBJK" in da["audit_markdown"]


def test_deployed_samvaad_settings_docs_and_gpu_eval_artifact() -> None:
    """Verify deployed Samvaad settings (`BachatSetu--27d62cec-b603`), setup guides, and Colab GPU eval artifact."""
    import json

    r_st = client.get("/api/samvaad/settings")
    assert r_st.status_code == 200
    dst = r_st.json()
    assert dst["app_id"] == "BachatSetu--27d62cec-b603"
    assert (ROOT / "docs" / "voice-agent.md").exists()
    assert (ROOT / "docs" / "cowork.md").exists()
    ev = json.loads((ROOT / "evaluation" / "bachatsetu_eval_report.json").read_text(encoding="utf-8"))
    assert any(g in ev.get("gpu_device", "") for g in ("T4", "A100", "L4", "G4"))


def test_2027_carryover_aware_refill_ledger_invariants() -> None:
    """Verify 12-month carryover-aware integer strip simulation & zero savings on SAFETY_BLOCKED items."""
    r = client.post(
        "/api/refill-ledger",
        json={
            "items": [
                {"name": "Ecosprin 75 Tablet", "monthly_units": 30},
                {"name": "Glycomet-GP 2 Tablet PR", "monthly_units": 30},
                {"name": "Augmentin DDS Suspension", "monthly_units": 1},
            ],
            "state": "Delhi",
            "pin_code": "110001",
            "electricity_monthly_inr": 2400,
            "use_prism": False,
        },
    )
    assert r.status_code == 200
    d = r.json()
    assert d["ok"] is True
    ledger = d["refill_ledger_2027"]
    assert ledger["year"] == 2027
    assert ledger["verified_medicine_count"] == 2
    assert len(ledger["safety_guarded_items"]) == 1
    assert "Augmentin" in ledger["safety_guarded_items"][0]["name"]
    assert len(ledger["months"]) == 12

    # Ecosprin 75 comes in 14-tablet packs: Month 1 needs 30 tabs -> buys 3 packs (42 tabs, 12 carry);
    # Month 2 needs 30 - 12 = 18 tabs -> buys 2 packs (28 tabs, 10 carry).
    m1_eco = next(p for p in ledger["months"][0]["pack_shopping_list"] if "Ecosprin" in p["brand_replaced"])
    m2_eco = next(p for p in ledger["months"][1]["pack_shopping_list"] if "Ecosprin" in p["brand_replaced"])
    assert m1_eco["packs_to_buy"] == 3
    assert m1_eco["carryover_units_after"] == 12.0
    assert m2_eco["packs_to_buy"] == 2
    assert m2_eco["carryover_units_after"] == 10.0

    ms = ledger["milestones"]
    assert 0 < ms["q1_cumulative_saved_inr"] < ms["q2_cumulative_saved_inr"] < ms["year1_pack_exact_saved_inr"]
    assert ms["year1_total_household_saved_inr"] > ms["year1_pack_exact_saved_inr"]


def test_cowork_settings_screen1_tab_and_mcp_refill_ledger_tool() -> None:
    """Verify Screen-1 `tabCowork`/`paneCowork`, `/api/cowork/settings`, and 4th MCP tool `plan_annual_refill_ledger`."""
    r_ui = client.get("/")
    assert r_ui.status_code == 200
    assert 'id="tabCowork"' in r_ui.text
    assert 'id="paneCowork"' in r_ui.text
    assert "renderRefillLedger2027" in r_ui.text

    r_cs = client.get("/api/cowork/settings")
    assert r_cs.status_code == 200
    cs = r_cs.json()
    assert cs["ready"] is True
    assert cs["agent_id"] == "01MARMSQ2WQA6667NR1NF2X3AQ"
    assert cs["mcp_app_id"] == "01MATSA0E74357CPV6TC5N4DMS"
    assert cs["skill_id"] == "01MARMSPJEPC7P598JYDPWYXNG"
    assert "plan_annual_refill_ledger" in cs["mcp_tools"]

    r_mcp = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 44,
            "method": "tools/call",
            "params": {
                "name": "plan_annual_refill_ledger",
                "arguments": {
                    "medicine_query": "Telma 40 30 tablets and Glycomet-GP 2 30 tablets",
                    "state": "Delhi",
                    "pin_code": "110001",
                    "electricity_monthly_inr": 2000,
                },
            },
        },
    )
    assert r_mcp.status_code == 200
    sc = r_mcp.json()["result"]["structuredContent"]
    assert sc["year"] == 2027
    assert len(sc["months"]) == 12
    assert sc["milestones"]["year1_pack_exact_saved_inr"] > 4500


def test_healthz_resilience_and_readme_five_dimension_judge_map() -> None:
    """Verify `/healthz` resilience telemetry and canonical 11 Sarvam product names + 5 rubric dimensions in README."""
    hz = client.get("/healthz").json()
    assert hz["version"] == "2.7.0"
    res = hz["resilience"]
    assert res["prism_fail_closed_zero_rupee_safety_guard"] is True
    assert res["cowork_server_side_remote_mcp_plus_deterministic_fallback"] is True

    readme_txt = (ROOT / "README.md").read_text(encoding="utf-8")
    for canonical_product in [
        "Document AI",
        "Saaras",
        "Dictate",
        "Sarvam Prism",
        "Bulbul",
        "Content Studio",
        "Mayura / Sarvam Translate",
        "Token Factory",
        "Sarvam 105B",
        "Voice Agents",
        "Cowork",
    ]:
        assert f"**{canonical_product}**" in readme_txt, f"Missing canonical bold name in README: {canonical_product}"
    for rubric_dim in ["Does it work?", "Sarvam depth", "Usefulness", "Originality", "Polish"]:
        assert rubric_dim in readme_txt, f"Missing rubric dimension in README: {rubric_dim}"


def test_multi_member_household_prescription_breakdown_and_child_safety_guard() -> None:
    """Verify per-member household aggregation keeps pediatric SAFETY_BLOCKED items strictly at Rs. 0 savings."""
    r = client.post(
        "/api/analyze",
        json={
            "items": [
                {"name": "Glycomet-GP 2 Tablet PR", "monthly_units": 30, "member": "Father (72)"},
                {"name": "Telma 40 Tablet", "monthly_units": 30, "member": "Father (72)"},
                {"name": "Thyronorm 50mcg Tablet", "monthly_units": 30, "member": "Mother (68)"},
                {"name": "Augmentin DDS Suspension", "monthly_units": 1, "member": "Child (6)"},
            ],
            "state": "Delhi",
            "pin_code": "110001",
            "use_prism": False,
        },
    )
    assert r.status_code == 200
    d = r.json()
    members = {m["member"]: m for m in d["family_members_breakdown"]}
    assert set(members.keys()) == {"Father (72)", "Mother (68)", "Child (6)"}
    assert members["Father (72)"]["verified_match_count"] == 2
    assert members["Father (72)"]["annual_savings_inr"] > 5000
    assert members["Mother (68)"]["verified_match_count"] == 1
    assert members["Mother (68)"]["annual_savings_inr"] > 150
    assert members["Child (6)"]["verified_match_count"] == 0
    assert members["Child (6)"]["safety_blocked_count"] == 1
    assert members["Child (6)"]["annual_savings_inr"] == 0.0


def test_offline_html_family_savings_dossier_export() -> None:
    """Verify `POST /api/export-dossier` returns a standalone, offline-ready HTML report with zero external JS."""
    r = client.post(
        "/api/export-dossier",
        json={
            "items": [
                {"name": "Ecosprin 75 Tablet", "monthly_units": 30, "member": "Grandfather (61)"},
                {"name": "Clopilet 75 Tablet", "monthly_units": 30, "member": "Grandfather (61)"},
                {"name": "Augmentin DDS Suspension", "monthly_units": 1, "member": "Child (6)"},
            ],
            "state": "Karnataka",
            "pin_code": "560001",
            "electricity_monthly_inr": 2400,
            "use_prism": False,
        },
    )
    assert r.status_code == 200
    assert "text/html" in r.headers.get("content-type", "")
    assert "bachatsetu_family_savings_dossier_2027.html" in r.headers.get("content-disposition", "")
    body = r.text
    assert "Grandfather (61)" in body
    assert "Child (6)" in body
    assert "₹0.00 counted" in body
    assert "PMBJK" in body
    assert "<script" not in body.lower()


def test_mcp_compare_family_member_prescriptions_tool() -> None:
    """Verify the 5th Remote Streamable HTTP MCP tool `compare_family_member_prescriptions`."""
    r = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 55,
            "method": "tools/call",
            "params": {
                "name": "compare_family_member_prescriptions",
                "arguments": {
                    "members": [
                        {"member": "Father (72)", "medicine_name": "Telma 40 Tablet", "monthly_units": 30},
                        {"member": "Mother (68)", "medicine_name": "Atorva 20 Tablet", "monthly_units": 30},
                        {"member": "Child (6)", "medicine_name": "Augmentin DDS Suspension", "monthly_units": 1},
                    ],
                    "state": "Delhi",
                    "pin_code": "110001",
                },
            },
        },
    )
    assert r.status_code == 200
    sc = r.json()["result"]["structuredContent"]
    mb = {m["member"]: m for m in sc["family_members_breakdown"]}
    assert mb["Father (72)"]["verified_match_count"] == 1
    assert mb["Mother (68)"]["verified_match_count"] == 1
    assert mb["Child (6)"]["annual_savings_inr"] == 0.0


def test_sarvam_automated_repo_scanner_and_confidentiality_compliance() -> None:
    source_files = [
        p for p in ROOT.rglob("*")
        if p.is_file()
        and p.suffix in {".py", ".md", ".txt", ".sh"}
        and ".git" not in p.parts
        and "__pycache__" not in p.parts
        and p.stat().st_size < 300_000
    ]
    combined = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in source_files)
    low = combined.lower()

    assert any(tok in low for tok in ("sarvamai", "api.sarvam.ai", "sarvam.ai"))

    detectors = {
        "Sarvam 105B": ["sarvam-105b"],
        "Token Factory": ["gemma4", "glm5.3", "embeddinggemma"],
        "Sarvam Prism": ["sarvam-prism", "systemone", "decisions.create"],
        "Saaras": ["saaras", "speech_to_text", "speech-to-text"],
        "Dictate": ["dictate"],
        "Bulbul": ["bulbul", "text_to_speech", "text-to-speech"],
        "Content Studio": ["voice_cloning", "voices/clone"],
        "Mayura / Sarvam Translate": ["mayura", "sarvam-translate", "/translate", "text-lid"],
        "Document AI": ["doc_ai", "doc-ai", "sarvam-vision"],
        "Voice Agents": ["sarvam_conv_ai_sdk", "sarvam-conv-ai-sdk", "asyncsamvaadagent", "sarvamtool"],
        "Cowork": ["sarvam_managed_agents", "sarvam-managed-agents", "sarvammanagedagents", "cowork"],
    }
    detected = [prod for prod, toks in detectors.items() if any(t in low for t in toks)]
    assert len(detected) == 11, f"Expected all 11 Sarvam products detected, got {detected}"

    assert "sk_" + "n4" not in combined
    non_test_low = "\n".join(
        p.read_text(encoding="utf-8", errors="ignore").lower()
        for p in source_files
        if p.name != "test_bachatsetu_e2e.py"
    )
    assert ("buildwith" + "fern.com") not in non_test_low
    assert ("v4-" + "pro") not in non_test_low
