# `BachatSetu` (`बचत-सेतु`) v2.5 — Reproducible 1,000-Query 5-Split Clinical Dosage-Safety, 11-Language, Phonetic Voice & Spatial PIN Benchmark (Google Colab NVIDIA Tensor-Core GPU)

*Generated via [`scripts/colab_gpu_v3_full_benchmark.py`](../scripts/colab_gpu_v3_full_benchmark.py) on Google Colab NVIDIA `Tesla T4 (sm_75)` GPU (`torch.float16` Tensor Cores — `24,000` `384-d` vectors encoded in `30.51s`, `2026-12-27T03:37:10Z`). Raw metrics artifact: [`bachatsetu_eval_report.json`](bachatsetu_eval_report.json).*

## 1. Public India Corpus & Full `24,000`-Vector Index Scale

| Dataset / Graph Layer | Scanned / Raw Records | Active Production Graph & Vector Nodes | Source |
|---|---:|---:|---|
| **Indian Branded Medicines** | `253,973` (`246,040` active) | `17,255` SKUs (**`100%` dense-embedded**; `14,055` exact-matched + `3,200` safety-trap SKUs; `144,918` total Indian brands map to PMBJP) | Public `A-Z Indian Medicine Dataset` |
| **PMBJP Jan Aushadhi Generics** | `2,439` Drug Codes | `2,052` priced items (`1,905` distinct canonical `form + multi-salt + strength` compositions; `100%` dense-embedded) | Official PMBJP Product Basket (`janaushadhi.gov.in`) |
| **PMBJP Jan Aushadhi Kendra Pharmacies** | `22,306` Active Stores | `22,306` stores across `36` States/UTs & `9,016` Indian 6-digit PIN codes | Official PMBJP Store Directory (`janaushadhi.gov.in`) |
| **Central & State Household Subsidies** | `4,693` Schemes | `4,693` schemes across `37` jurisdictions (`Central` + 36 States/UTs; `100%` dense-embedded) | Official `myScheme.gov.in` Catalogue |

---

## 2. Head-to-Head Quantitative Results (`N = 1,000` Queries Across 5 Splits)

| Evaluation Split | `BachatSetu` v2.5 (`Samyama Graph` + `Sarvam` Guardrails) | Dense Multilingual Vector Top-1 (`multilingual-e5-small`) | Lexical / Exact Baseline |
|---|---:|---:|---:|
| **Split A (`N = 330`, all 11 supported Indian languages):** Brand $\to$ Exact PMBJP Salt + Strength + Form Match | **`100.0%`** *(Median **`79.8%`** / Mean **`76.0%`** per-unit ₹ savings)* | `25.45%` | `4.85%` |
| **Split B (`N = 250`):** Adversarial Clinical Safety Traps (`100` Wrong-`mg` + `90` Missing-Combo + `60` Multilingual OOD) | **`100.0%` Safe Rejection** *(`0%` unsafe substitutions)* | `24.0%` *(cosine $\ge 0.83$ threshold; `0.0%` unconstrained)* | — |
| **Split C (`N = 180`, 37 Jurisdictions):** Cross-State `myScheme-4693` Subsidy Jurisdiction Validity | **`100.0%`** *(`0` cross-state leaks)* | Leaks without `:APPLICABLE_IN` | — |
| **Split D (`N = 120`):** Noisy Phonetic Indic Voice STT + Single-Letter Combo + Pack-Quantity Clauses | **`98.33%`** *(Phonetic Consonant-Skeleton + Strength & Combo Lock)* | — | `0.0%` *(Exact String)* |
| **Split E (`N = 120`, 36 States/UTs):** Official `22,306`-Kendra 6-Digit PIN Spatial Resolution | **`100.0%`** *(Exact `PMBJK` Code + GPS Maps)* | — | — |

### Key Clinical & Voice Engineering Findings
1. **Why Dense Vectors Fail Clinical Dosage Safety (`Split B`, `N = 250`):** On the `190` pharmaceutical strength & combination traps, standard dense vector retrieval with a calibrated cosine threshold (`0.83`) rejects the `60` non-medical out-of-domain queries (`60 / 250 = 24.0%`), **but fails `100%` of the `190` clinical dosage/combination traps** — because sibling formulations like `Amoxycillin 250mg + Clavulanic Acid 125mg` and `Amoxycillin 500mg + Clavulanic Acid 125mg` achieve `> 0.93` cosine similarity in dense embedding space. Combining **Samyama Graph's deterministic canonical composition edges** with **`Sarvam Prism` (`POST /v2/systemone`) System-1 calibrated probability verification** eliminates `100%` of wrong-strength and partial-salt substitutions.
2. **Why Phonetic Consonant-Skeleton + Single-Letter Combination & Dosage Locking Reaches `98.33%` (`Split D`, `N = 120`):** Spoken Indian medicine brands transcribed across Indic scripts and English glosses routinely produce vowel/aspirate drift (`"Aagament's 625 10 tablets"`, `"Thyronor 50 30 tablets"`, `"Rosuvaas F 20 30 pills"`), where naive string matching achieves `0.0%`. Collapsing aspirates and vowels into a phonetic consonant skeleton while enforcing strict dosage-strength AND single-letter pharmaceutical combination modifier (`F`, `H`, `D`, `M`, `L`, `AM`, `GP`, `LC`, `AV`, `CV`) agreement recovers **`98.33%` (`118 / 120`)** of noisy spoken clauses with zero dropped combination salts.
