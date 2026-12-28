"""Carryover-Aware 12-Month (Jan–Dec 2027) Chronic Prescription Refill & Resolution Savings Ledger.

Real Indian pharmacy strips come in 10's, 14's, 15's, 20's, or 30's packs (e.g., Ecosprin 75 = 14 tabs,
Glycomet-GP 2 = 15 tabs, Telma 40 PMBJP #300 = 10 tabs). Families buy integer packs at the pharmacy
counter and carry leftover tablets/ml into the next month.

This module computes:
  1. Exact month-by-month (Jan 2027 – Dec 2027) integer pack purchases + carryover inventory for both
     branded prescriptions and verified PMBJP Jan Aushadhi generics.
  2. Strict zero-savings accounting (Rs. 0 generic savings) for any SAFETY_BLOCKED / non-identical item.
  3. Quarterly (Q1, Q2, Q3, Year-1, 5-Year) cumulative savings milestones + optional PM Surya Ghar
     monthly power-bill elimination for Track 03 (Save More Money / 2027 New Year Resolution).
"""

from __future__ import annotations

import math
from typing import Any

MONTH_LABELS_2027: list[str] = [
    "Jan 2027",
    "Feb 2027",
    "Mar 2027",
    "Apr 2027",
    "May 2027",
    "Jun 2027",
    "Jul 2027",
    "Aug 2027",
    "Sep 2027",
    "Oct 2027",
    "Nov 2027",
    "Dec 2027",
]


def build_2027_refill_ledger(
    *,
    line_items: list[dict[str, Any]],
    totals: dict[str, Any] | None = None,
    state: str = "All India",
    pin_code: str = "",
    nearby_kendras: dict[str, Any] | None = None,
    year: int = 2027,
) -> dict[str, Any]:
    """Simulate 12 months of carryover-aware integer strip/pack purchases and cumulative Rupee savings."""
    totals = totals or {}
    kendras = (nearby_kendras or {}).get("results") or []
    k0 = kendras[0] if kendras else {}
    nearest_kendra = (
        {
            "code": k0.get("code", ""),
            "address": k0.get("address", ""),
            "district": k0.get("district", ""),
            "state": k0.get("state", state),
            "pin": k0.get("pin", pin_code),
            "maps_url": k0.get("maps_url", ""),
        }
        if k0
        else None
    )

    month_names = (
        MONTH_LABELS_2027
        if year == 2027
        else [f"{m.split()[0]} {year}" for m in MONTH_LABELS_2027]
    )

    verified_specs: list[dict[str, Any]] = []
    safety_guarded_items: list[dict[str, str]] = []

    for li in line_items or []:
        if li.get("status") != "EXACT_VERIFIED":
            b_info = li.get("brand") or {}
            safety_guarded_items.append(
                {
                    "name": b_info.get("name") or li.get("input_name", "Medicine"),
                    "safety_badge": li.get("safety_badge", "Safety Guardrail"),
                    "policy": "Keep doctor-prescribed brand (₹0 generic savings counted)",
                }
            )
            continue

        b = li.get("brand") or {}
        g = li.get("pmbjp_generic") or {}
        monthly_need = max(1.0, float(li.get("monthly_units") or 30.0))
        b_pack_units = max(1.0, float(b.get("pack_units") or 10.0))
        b_pack_mrp = max(0.0, float(b.get("pack_mrp") or 0.0))
        # Respect invoice-normalized unit price if billed_line_total_inr adjusted monthly_brand_inr
        eff_b_unit = float(b.get("unit_price") or 0.0)
        if eff_b_unit > 0 and b_pack_units > 0:
            b_pack_mrp = round(eff_b_unit * b_pack_units, 2)

        g_pack_units = max(1.0, float(g.get("pack_units") or 10.0))
        g_pack_mrp = max(0.0, float(g.get("pack_mrp") or 0.0))

        verified_specs.append(
            {
                "brand_name": b.get("name", li.get("input_name", "")),
                "salt_composition": b.get("salt_composition", ""),
                "unit_kind": b.get("unit_kind", "tablet"),
                "monthly_units": monthly_need,
                "brand_pack_units": b_pack_units,
                "brand_pack_mrp": b_pack_mrp,
                "drug_code": str(g.get("drug_code", "")),
                "generic_name": g.get("generic_name", ""),
                "unit_size": g.get("unit_size", ""),
                "pmbjp_pack_units": g_pack_units,
                "pmbjp_pack_mrp": g_pack_mrp,
                "brand_carry": 0.0,
                "pmbjp_carry": 0.0,
                "annual_brand_packs": 0,
                "annual_pmbjp_packs": 0,
                "annual_brand_outlay": 0.0,
                "annual_pmbjp_outlay": 0.0,
            }
        )

    annual_utility_sub = float(totals.get("annual_utility_subsidy_potential_inr") or 0.0)
    monthly_utility_sub = round(annual_utility_sub / 12.0, 2) if annual_utility_sub > 0 else 0.0

    months_out: list[dict[str, Any]] = []
    cum_brand = 0.0
    cum_pmbjp = 0.0
    cum_med_saved = 0.0
    cum_combined_saved = 0.0

    for m_idx, m_lbl in enumerate(month_names, start=1):
        m_brand_outlay = 0.0
        m_pmbjp_outlay = 0.0
        shopping_list: list[dict[str, Any]] = []

        for sp in verified_specs:
            need = sp["monthly_units"]

            # Brand integer pack simulation with carryover
            b_deficit = max(0.0, need - sp["brand_carry"])
            b_packs = int(math.ceil(b_deficit / sp["brand_pack_units"] - 1e-9)) if b_deficit > 1e-9 else 0
            sp["brand_carry"] = round(sp["brand_carry"] + b_packs * sp["brand_pack_units"] - need, 3)
            b_cost = round(b_packs * sp["brand_pack_mrp"], 2)

            # PMBJP Jan Aushadhi integer pack simulation with carryover
            g_deficit = max(0.0, need - sp["pmbjp_carry"])
            g_packs = int(math.ceil(g_deficit / sp["pmbjp_pack_units"] - 1e-9)) if g_deficit > 1e-9 else 0
            sp["pmbjp_carry"] = round(sp["pmbjp_carry"] + g_packs * sp["pmbjp_pack_units"] - need, 3)
            g_cost = round(g_packs * sp["pmbjp_pack_mrp"], 2)

            sp["annual_brand_packs"] += b_packs
            sp["annual_pmbjp_packs"] += g_packs
            sp["annual_brand_outlay"] = round(sp["annual_brand_outlay"] + b_cost, 2)
            sp["annual_pmbjp_outlay"] = round(sp["annual_pmbjp_outlay"] + g_cost, 2)

            m_brand_outlay = round(m_brand_outlay + b_cost, 2)
            m_pmbjp_outlay = round(m_pmbjp_outlay + g_cost, 2)

            shopping_list.append(
                {
                    "drug_code": sp["drug_code"],
                    "generic_name": sp["generic_name"],
                    "brand_replaced": sp["brand_name"],
                    "packs_to_buy": g_packs,
                    "unit_size": sp["unit_size"],
                    "pack_mrp": sp["pmbjp_pack_mrp"],
                    "line_outlay_inr": g_cost,
                    "carryover_units_after": round(sp["pmbjp_carry"], 1),
                }
            )

        m_saved = round(m_brand_outlay - m_pmbjp_outlay, 2)
        cum_brand = round(cum_brand + m_brand_outlay, 2)
        cum_pmbjp = round(cum_pmbjp + m_pmbjp_outlay, 2)
        cum_med_saved = round(cum_brand - cum_pmbjp, 2)
        cum_combined_saved = round(cum_med_saved + monthly_utility_sub * m_idx, 2)

        months_out.append(
            {
                "month_index": m_idx,
                "label": m_lbl,
                "brand_cash_outlay_inr": m_brand_outlay,
                "pmbjp_cash_outlay_inr": m_pmbjp_outlay,
                "month_medicine_saved_inr": m_saved,
                "cumulative_medicine_saved_inr": cum_med_saved,
                "cumulative_combined_saved_inr": cum_combined_saved,
                "pack_shopping_list": shopping_list,
            }
        )

    per_medicine_summary = [
        {
            "brand_name": sp["brand_name"],
            "salt_composition": sp["salt_composition"],
            "pmbjp_drug_code": sp["drug_code"],
            "pmbjp_generic_name": sp["generic_name"],
            "unit_size": sp["unit_size"],
            "annual_units_consumed": round(sp["monthly_units"] * 12.0, 1),
            "annual_brand_packs": sp["annual_brand_packs"],
            "annual_pmbjp_packs": sp["annual_pmbjp_packs"],
            "annual_brand_outlay_inr": sp["annual_brand_outlay"],
            "annual_pmbjp_outlay_inr": sp["annual_pmbjp_outlay"],
            "annual_pack_exact_saved_inr": round(max(0.0, sp["annual_brand_outlay"] - sp["annual_pmbjp_outlay"]), 2),
            "end_of_year_carryover_units": round(sp["pmbjp_carry"], 1),
        }
        for sp in verified_specs
    ]

    q1_saved = months_out[2]["cumulative_medicine_saved_inr"] if len(months_out) >= 3 else 0.0
    q2_saved = months_out[5]["cumulative_medicine_saved_inr"] if len(months_out) >= 6 else 0.0
    q3_saved = months_out[8]["cumulative_medicine_saved_inr"] if len(months_out) >= 9 else 0.0
    y1_saved = max(0.0, cum_med_saved)

    return {
        "year": year,
        "state": state,
        "pin_code": pin_code,
        "nearest_kendra": nearest_kendra,
        "verified_medicine_count": len(verified_specs),
        "safety_guarded_items": safety_guarded_items,
        "milestones": {
            "q1_cumulative_saved_inr": round(max(0.0, q1_saved), 2),
            "q2_cumulative_saved_inr": round(max(0.0, q2_saved), 2),
            "q3_cumulative_saved_inr": round(max(0.0, q3_saved), 2),
            "year1_brand_pack_outlay_inr": cum_brand,
            "year1_pmbjp_pack_outlay_inr": cum_pmbjp,
            "year1_pack_exact_saved_inr": round(y1_saved, 2),
            "annual_utility_subsidy_inr": round(annual_utility_sub, 2),
            "year1_total_household_saved_inr": round(y1_saved + annual_utility_sub, 2),
            "five_year_projected_saved_inr": round(
                float(totals.get("five_year_medicine_savings_inr") or (y1_saved * 5.0)), 2
            ),
        },
        "per_medicine_annual_packs": per_medicine_summary,
        "months": months_out,
    }
