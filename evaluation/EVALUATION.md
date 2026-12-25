# `BachatSetu` (`बचत-सेतु`) — Reproducible 544-Query Clinical Dosage-Safety & Jurisdiction Benchmark

*Generated via [`scripts/colab_build_bachatsetu_kg.py`](../scripts/colab_build_bachatsetu_kg.py) on Google Colab High-RAM runtime (`2026-12-25T04:08:46Z`). Raw metrics artifact: [`bachatsetu_eval_report.json`](bachatsetu_eval_report.json).*

## 1. Public India Corpus Scale

| Dataset / Graph Layer | Scanned / Raw Records | Active Production Graph Nodes | Source |
|---|---:|---:|---|
| **Indian Branded Medicines** | `253,973` (`246,040` active) | `17,255` SKUs (`14,055` exact-matched + `3,200` safety-trap SKUs; `144,918` total Indian brands map to PMBJP) | Public `A-Z Indian Medicine Dataset` |
| **PMBJP Jan Aushadhi Generics** | `2,439` Drug Codes | `2,052` priced items (`1,905` distinct canonical `form + multi-salt + strength` compositions) | Official PMBJP Product Basket (`janaushadhi.gov.in`) |
| **Central & State Household Subsidies** | `4,693` Schemes | `4,693` schemes across `37` jurisdictions (`Central` + 36 States/UTs) | Official `myScheme.gov.in` Catalogue |

---

## 2. Head-to-Head Quantitative Results (`N = 544` Queries)

| Evaluation Split | `BachatSetu` (`Samyama Graph` + `Sarvam` Guardrails) | Dense Multilingual Vector Top-1 (`multilingual-e5-small`) | Lexical Token Search |
|---|---:|---:|---:|
| **Split A (`N = 250`, 10 Indian languages):** Brand $\to$ Exact PMBJP Salt + Strength + Form Match | **`100.0%`** *(Median **`80.5%`** / Mean **`76.9%`** per-unit ₹ savings)* | `29.2%` | `5.2%` |
| **Split B (`N = 150`):** Adversarial Clinical Safety Traps (`60` Wrong-`mg` + `50` Missing-Combo + `40` Out-of-Domain) | **`100.0%` Safe Rejection** *(`0%` unsafe substitutions)* | `26.67%` *(cosine $\ge 0.83$ threshold; `0.0%` unconstrained)* | — |
| **Split C (`N = 144`, 37 States/UTs):** Cross-State `myScheme-4693` Subsidy Jurisdiction Validity | **`100.0%`** *(`0` cross-state leaks)* | `100.0%` *(on explicit-state subset; leaks without `:APPLICABLE_IN`)* | — |

### Key Clinical Engineering Finding
On **Split B (`110` pharmaceutical strength & combination traps)**, standard dense vector retrieval with a calibrated cosine threshold (`0.83`) rejects the `40` non-medical out-of-domain queries (`40 / 150 = 26.67%`), **but fails `100%` of the `110` clinical dosage/combination traps** — because sibling formulations like `Amoxycillin 250mg + Clavulanic Acid 125mg` and `Amoxycillin 500mg + Clavulanic Acid 125mg` achieve `> 0.93` cosine similarity in dense embedding space. Combining **Samyama Graph's deterministic canonical composition edges** with **`Sarvam Prism` (`POST /v2/systemone`) System-1 calibrated probability verification** eliminates `100%` of wrong-strength and partial-salt substitutions.
