"""Multi-Member Household Rx Attribution & Self-Contained Offline HTML Dossier Generator (v2.7.0).

Indian households typically manage prescriptions across 2–4 family members (elderly parents on chronic
diabetes/BP/thyroid therapy, adults, and children) under one monthly household budget.

Provides:
  1. `summarize_by_family_member(line_items)`: Aggregates verified brand vs. PMBJP outlays, annual
     Rupee savings, and safety-guarded items per family member (`₹0` counted on `SAFETY_BLOCKED` items).
  2. `render_offline_family_dossier_html(analysis)`: Produces a zero-dependency, offline-viewable,
     smartphone- and print-friendly `.html` household savings & physician verification dossier.
"""

from __future__ import annotations

import html
from typing import Any


def _esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""))


def summarize_by_family_member(line_items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Aggregate monthly & annual medicine outlays and safety blocks per household member."""
    buckets: dict[str, dict[str, Any]] = {}
    order: list[str] = []

    for li in line_items or []:
        member = str(li.get("member") or "Family").strip() or "Family"
        if member not in buckets:
            order.append(member)
            buckets[member] = {
                "member": member,
                "item_count": 0,
                "verified_match_count": 0,
                "safety_blocked_count": 0,
                "monthly_brand_inr": 0.0,
                "monthly_pmbjp_inr": 0.0,
                "monthly_savings_inr": 0.0,
                "annual_savings_inr": 0.0,
                "medicines": [],
            }
        b = buckets[member]
        b["item_count"] += 1
        b_info = li.get("brand") or {}
        med_label = b_info.get("name") or li.get("input_name", "Medicine")
        b["medicines"].append(med_label)

        if li.get("status") == "EXACT_VERIFIED":
            b["verified_match_count"] += 1
            b["monthly_brand_inr"] = round(b["monthly_brand_inr"] + float(li.get("monthly_brand_inr") or 0.0), 2)
            b["monthly_pmbjp_inr"] = round(b["monthly_pmbjp_inr"] + float(li.get("monthly_pmbjp_inr") or 0.0), 2)
            b["monthly_savings_inr"] = round(b["monthly_savings_inr"] + float(li.get("monthly_savings_inr") or 0.0), 2)
            b["annual_savings_inr"] = round(b["annual_savings_inr"] + float(li.get("annual_savings_inr") or 0.0), 2)
        else:
            b["safety_blocked_count"] += 1

    out = []
    for m in order:
        row = buckets[m]
        mb = row["monthly_brand_inr"]
        ms = row["monthly_savings_inr"]
        row["savings_pct"] = round((ms / mb) * 100.0, 1) if mb > 0 else 0.0
        out.append(row)
    return out


def render_offline_family_dossier_html(analysis: dict[str, Any]) -> str:
    """Render a standalone, zero-external-asset HTML dossier for offline phone storage & doctor review."""
    totals = analysis.get("totals") or {}
    state = analysis.get("state") or "All India"
    pin_code = analysis.get("pin_code") or "—"
    summary = analysis.get("localized_summary") or analysis.get("english_summary") or ""
    members = analysis.get("family_members_breakdown") or summarize_by_family_member(analysis.get("line_items") or [])
    ledger = analysis.get("refill_ledger_2027") or {}
    kendras = (analysis.get("nearby_kendras") or {}).get("results") or []
    subsidies = analysis.get("subsidies") or []
    interactions = analysis.get("interactions") or []

    member_rows = "".join(
        f"<tr>"
        f"<td><b>{_esc(m['member'])}</b></td>"
        f"<td>{_esc(', '.join(m.get('medicines') or []))}</td>"
        f"<td>{m['verified_match_count']} verified · {m['safety_blocked_count']} safety-guarded</td>"
        f"<td>₹{m['monthly_brand_inr']:,.2f} → <b>₹{m['monthly_pmbjp_inr']:,.2f}</b></td>"
        f"<td style='color:#047857;font-weight:700'>₹{m['annual_savings_inr']:,.2f}/yr ({m['savings_pct']}%)</td>"
        f"</tr>"
        for m in members
    )

    med_rows = []
    for li in analysis.get("line_items") or []:
        b = li.get("brand") or {}
        member_tag = _esc(li.get("member") or "Family")
        if li.get("status") == "EXACT_VERIFIED":
            g = li.get("pmbjp_generic") or {}
            med_rows.append(
                f"<tr>"
                f"<td>{_esc(b.get('name'))}<br><small>{member_tag} · {_esc(b.get('salt_composition'))}</small></td>"
                f"<td>{_esc(li.get('monthly_units'))} {_esc(b.get('unit_kind', 'unit'))}s/mo</td>"
                f"<td style='color:#065F46'><b>PMBJP #{_esc(g.get('drug_code'))}</b> {_esc(g.get('generic_name'))}<br>"
                f"<small>Pack {_esc(g.get('unit_size'))} · ₹{_esc(g.get('pack_mrp'))}</small></td>"
                f"<td>₹{float(li.get('monthly_brand_inr') or 0):,.2f} → <b>₹{float(li.get('monthly_pmbjp_inr') or 0):,.2f}</b></td>"
                f"<td style='color:#047857;font-weight:700'>₹{float(li.get('annual_savings_inr') or 0):,.2f}/yr</td>"
                f"</tr>"
            )
        else:
            med_rows.append(
                f"<tr style='background:#FFFBEB'>"
                f"<td>{_esc(b.get('name') or li.get('input_name'))}<br><small>{member_tag} · {_esc(b.get('salt_composition', ''))}</small></td>"
                f"<td>{_esc(li.get('monthly_units'))}</td>"
                f"<td style='color:#B45309'><b>🛡️ {_esc(li.get('safety_badge'))}</b><br>"
                f"<small>Keep doctor-prescribed brand (no unsafe substitution)</small></td>"
                f"<td>—</td>"
                f"<td style='color:#B45309;font-weight:700'>₹0.00 counted</td>"
                f"</tr>"
            )

    ledger_rows = ""
    for m in (ledger.get("months") or [])[:6]:
        packs = " · ".join(
            f"#{_esc(p['drug_code'])} ×{p['packs_to_buy']}"
            + (f" (+{p['carryover_units_after']} carry)" if p.get("carryover_units_after", 0) > 0 else "")
            for p in (m.get("pack_shopping_list") or [])
        )
        ledger_rows += (
            f"<tr><td><b>{_esc(m.get('label'))}</b></td><td>{packs}</td>"
            f"<td>₹{float(m.get('brand_cash_outlay_inr') or 0):,.2f} → <b>₹{float(m.get('pmbjp_cash_outlay_inr') or 0):,.2f}</b></td>"
            f"<td style='color:#047857;font-weight:700'>₹{float(m.get('cumulative_medicine_saved_inr') or 0):,.2f}</td></tr>"
        )

    kendra_html = (
        "".join(
            f"<li><b>{_esc(k.get('code'))}</b> (PIN {_esc(k.get('pin'))}) — {_esc(k.get('address'))}, "
            f"{_esc(k.get('district'))}, {_esc(k.get('state'))} "
            f"(<a href='{_esc(k.get('maps_url'))}'>Google Maps</a>)</li>"
            for k in kendras[:3]
        )
        or "<li>Enter a 6-digit Indian PIN code on BachatSetu to list nearest stores.</li>"
    )

    sub_html = (
        "".join(
            f"<li><b>{_esc(s.get('name'))}</b> (<code>{_esc(s.get('jurisdiction'))}</code>): {_esc(s.get('benefits'))}</li>"
            for s in subsidies[:4]
        )
        or "<li>No additional subsidy filters matched.</li>"
    )

    ix_html = ""
    if interactions:
        ix_items = "".join(
            f"<li><b>{_esc(' + '.join(ix.get('medicines') or []))}:</b> {_esc(ix.get('advisory'))}</li>"
            for ix in interactions
        )
        ix_html = f"<div class='warn'><b>⚠️ Clinical Multi-Drug Interaction Advisory:</b><ul>{ix_items}</ul></div>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BachatSetu (बचत-सेतु) v2.7 · Verified Family Medicine &amp; 2027 Savings Dossier</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; color: #0F172A; max-width: 960px; margin: 24px auto; padding: 0 16px; line-height: 1.5; }}
  .hdr {{ background: #064E3B; color: #FFF; padding: 20px 24px; border-radius: 14px; margin-bottom: 18px; }}
  .hdr h1 {{ margin: 0 0 6px; font-size: 22px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-top: 14px; }}
  .kpi {{ background: rgba(255,255,255,0.12); padding: 10px 12px; border-radius: 10px; }}
  .kpi small {{ display: block; color: #A7F3D0; font-size: 11.5px; }}
  .kpi b {{ font-size: 21px; }}
  h2 {{ font-size: 16px; margin: 22px 0 8px; color: #1E1B4B; border-bottom: 2px solid #E2E8F0; padding-bottom: 4px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-bottom: 14px; }}
  th, td {{ border: 1px solid #CBD5E1; padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #F1F5F9; }}
  .warn {{ background: #FFFBEB; border: 1.5px solid #FDE68A; padding: 12px 14px; border-radius: 10px; margin-bottom: 14px; font-size: 13px; }}
  .foot {{ font-size: 11.5px; color: #475569; margin-top: 22px; border-top: 1px solid #E2E8F0; padding-top: 10px; }}
</style>
</head>
<body>
  <div class="hdr">
    <h1>🇮🇳 BachatSetu (बचत-सेतु) v2.7 · Family Medicine &amp; 2027 Resolution Savings Dossier</h1>
    <div style="font-size:13.5px;color:#D1FAE5">State / UT: <b>{_esc(state)}</b> · PIN Code: <b>{_esc(pin_code)}</b> · Dual-Verified by Samyama Graph v1.18.0 + Sarvam Prism</div>
    <div class="kpis">
      <div class="kpi"><small>Monthly Medicine Outlay</small><b>₹{float(totals.get('monthly_brand_inr') or 0):,.0f} → ₹{float(totals.get('monthly_pmbjp_inr') or 0):,.0f}</b></div>
      <div class="kpi"><small>Verified Annual Medicine Savings</small><b>₹{float(totals.get('annual_medicine_savings_inr') or 0):,.0f}/yr ({_esc(totals.get('savings_pct', 0))}%)</b></div>
      <div class="kpi"><small>5-Year Chronic Refill Savings</small><b>₹{float(totals.get('five_year_medicine_savings_inr') or 0):,.0f}</b></div>
    </div>
    <p style="margin:12px 0 0;font-size:13.5px">{_esc(summary)}</p>
  </div>
  {ix_html}
  <h2>1. Per-Family-Member Monthly &amp; Annual Savings Breakdown</h2>
  <table>
    <thead><tr><th>Family Member</th><th>Prescribed Medicines</th><th>Verification</th><th>Monthly Cost</th><th>Annual Savings</th></tr></thead>
    <tbody>{member_rows}</tbody>
  </table>
  <h2>2. Physician &amp; Jan Aushadhi Pharmacist Salt-Equivalence Sheet</h2>
  <table>
    <thead><tr><th>Prescribed Brand &amp; Active Salt</th><th>Monthly Qty</th><th>Verified PMBJP Jan Aushadhi Generic</th><th>Monthly Brand → Generic</th><th>Annual Savings</th></tr></thead>
    <tbody>{''.join(med_rows)}</tbody>
  </table>
  <h2>3. 2027 Carryover-Aware Monthly Kendra Strip Schedule (Jan–Jun 2027)</h2>
  <table>
    <thead><tr><th>Month</th><th>Exact PMBJP Strips to Buy</th><th>Cash Outlay</th><th>Cumulative Saved</th></tr></thead>
    <tbody>{ledger_rows}</tbody>
  </table>
  <h2>4. Nearest Official PMBJP Jan Aushadhi Kendras</h2>
  <ul>{kendra_html}</ul>
  <h2>5. Jurisdiction-Locked Household Subsidies ({_esc(state)} + Central)</h2>
  <ul>{sub_html}</ul>
  <div class="foot">
    <b>Medical Disclaimer:</b> Informational price-transparency &amp; clinical dosage guardrail report generated at <code>https://bachatsetu.azurewebsites.net</code>. Always confirm any brand-to-generic switch or release-profile note (SR/PR/ER) with your registered physician or licensed pharmacist.
  </div>
</body>
</html>
"""
