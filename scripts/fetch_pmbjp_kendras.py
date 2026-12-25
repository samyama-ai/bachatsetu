#!/usr/bin/env python3
"""Fetch the complete official PMBJP Jan Aushadhi Kendra Store Directory across all 36 States/UTs
from the public `janaushadhi.gov.in:8443` API (`GET /api/kendra/getAllStateOfIndia` ->
`POST /api/v1/website/getAllKendraByStateDistrict`), omit personal mobile numbers/names for
public repository privacy hygiene, and update `data/bachatsetu_kendras_india.json.gz` + stats.
"""

from __future__ import annotations

import concurrent.futures
import gzip
import json
import re
import ssl
import urllib.request
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
PMBJP_API_BASE = "https://janaushadhi.gov.in:8443"


def fetch_all_kendras() -> list[dict[str, Any]]:
    ctx = ssl.create_default_context()
    tok_req = urllib.request.Request(
        f"{PMBJP_API_BASE}/auth/generateGuestToken",
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(tok_req, timeout=20, context=ctx) as r:
        token = json.loads(r.read())["responseBody"]

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0",
    }

    st_req = urllib.request.Request(f"{PMBJP_API_BASE}/api/kendra/getAllStateOfIndia", headers=headers)
    with urllib.request.urlopen(st_req, timeout=20, context=ctx) as r:
        st_json = json.loads(r.read())
    states = st_json.get("data") or st_json.get("responseBody") or []
    print(f"Fetched {len(states)} States/UTs from janaushadhi.gov.in")

    def _pull_state(st_obj: dict[str, Any]) -> list[dict[str, Any]]:
        scode = st_obj.get("stateCode") or st_obj.get("id")
        sname = (st_obj.get("stateNameInEnglish") or "").strip()
        if not scode:
            return []
        out_s: list[dict[str, Any]] = []
        pg = 0
        while pg < 40:
            try:
                kreq = urllib.request.Request(
                    f"{PMBJP_API_BASE}/api/v1/website/getAllKendraByStateDistrict",
                    data=json.dumps({
                        "pageIndex": pg,
                        "pageSize": 1000,
                        "stateId": int(scode),
                        "districtId": 0,
                        "pinCode": 0,
                        "storeCode": "",
                    }).encode(),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(kreq, timeout=30, context=ctx) as kr:
                    kb = json.loads(kr.read()).get("responseBody") or {}
                klist = kb.get("addKendraResponseList") or []
                if not klist:
                    break
                for k in klist:
                    if int(k.get("status") or 1) != 1:
                        continue
                    pcode = str(k.get("pinCode") or "").strip()
                    lat_s = str(k.get("latitude") or "").strip()
                    lon_s = str(k.get("longitude") or "").strip()
                    try:
                        lat = round(float(lat_s), 5) if lat_s and lat_s != "null" else None
                        lon = round(float(lon_s), 5) if lon_s and lon_s != "null" else None
                    except ValueError:
                        lat, lon = None, None
                    out_s.append({
                        "code": (k.get("storeCode") or "").strip(),
                        "state": (k.get("stateName") or sname).strip(),
                        "district": (k.get("districtName") or "").strip(),
                        "pin": pcode if len(pcode) == 6 and pcode.isdigit() else "",
                        "address": re.sub(r"\s+", " ", (k.get("kendraAddress") or "").strip())[:160],
                        "lat": lat,
                        "lon": lon,
                    })
                tot = int(kb.get("totalElement") or 0)
                if kb.get("isLastPage") or (tot and (pg + 1) * 1000 >= tot):
                    break
                pg += 1
            except Exception as exc:
                print(f"  [warn] {sname} page {pg}: {exc}")
                break
        return out_s

    all_kendras: list[dict[str, Any]] = []
    seen_codes: set[str] = set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for res_list in pool.map(_pull_state, states):
            for rec in res_list:
                if rec["code"] and rec["code"] not in seen_codes:
                    seen_codes.add(rec["code"])
                    all_kendras.append(rec)

    all_kendras.sort(key=lambda x: (x["state"], x["pin"], x["code"]))
    return all_kendras


def main() -> None:
    kendras = fetch_all_kendras()
    pins = len({k["pin"] for k in kendras if k["pin"]})
    states_cov = len({k["state"] for k in kendras if k["state"]})
    print(f"Indexed {len(kendras):,} active PMBJP Jan Aushadhi Kendras across {states_cov} States/UTs and {pins:,} PIN codes!")

    k_path = ROOT_DIR / "data" / "bachatsetu_kendras_india.json.gz"
    with gzip.open(k_path, "wt", encoding="utf-8", compresslevel=9) as f:
        json.dump(
            {"version": "2.0.0", "count": len(kendras), "pincodes_covered": pins, "kendras": kendras},
            f,
            ensure_ascii=False,
            separators=(",", ":"),
        )
    print(f"Saved {k_path} ({k_path.stat().st_size / (1024*1024):.2f} MB)")

    # Sync count metadata into pharma_kg and eval_report
    pkg_path = ROOT_DIR / "data" / "bachatsetu_pharma_kg.json.gz"
    if pkg_path.exists():
        with gzip.open(pkg_path, "rt", encoding="utf-8") as f:
            pkg = json.load(f)
        pkg.setdefault("stats", {})["official_pmbjp_kendras_indexed"] = len(kendras)
        pkg["stats"]["kendra_pincodes_covered"] = pins
        with gzip.open(pkg_path, "wt", encoding="utf-8", compresslevel=9) as f:
            json.dump(pkg, f, ensure_ascii=False, separators=(",", ":"))

    ev_path = ROOT_DIR / "evaluation" / "bachatsetu_eval_report.json"
    if ev_path.exists():
        ev = json.loads(ev_path.read_text(encoding="utf-8"))
        ev.setdefault("dataset_scale", {})["official_pmbjp_kendras_indexed"] = len(kendras)
        ev["dataset_scale"]["kendra_pincodes_covered"] = pins
        ev_path.write_text(json.dumps(ev, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
