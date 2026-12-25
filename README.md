# BachatSetu (`बचत-सेतु`) — Multilingual Indian Medicine Bill & Household Subsidy Savings Engine

> **Sarvam Year-End Hackathon (`Dec 25 – 30, 2026`) · Track 03: `Save More Money`**  
> *Snap or speak any Indian medicine bill or household expense — uncover salt-exact government **PMBJP Jan Aushadhi** generic savings (`2,439` official codes vs. `253,973` Indian brands), clinical drug-interaction alerts, and state-verified **`myScheme`** household subsidies (`4,693` schemes), spoken back in your language.*

- **Live HTTPS Demo:** [`https://bachatsetu.azurewebsites.net`](https://bachatsetu.azurewebsites.net)
- **Team:** **`Samyama`** (Sandeep Kunkunuru & Madhulatha Mandarapu · [Samyama.AI](https://samyama.ai))
- **License:** Apache-2.0

---

## Why `BachatSetu`? (The Population-Scale Indian Household Problem)

Over **60% of out-of-pocket healthcare spending in India** goes toward branded prescription medicines. Families managing chronic diabetes, hypertension, thyroid, cardiac, and respiratory conditions routinely pay **₹1,500 – ₹5,000/month** (`₹18,000 – ₹60,000/year`) for branded strips when **chemically identical active pharmaceutical salts** are sold at **50% – 85% lower government-regulated prices** across **14,000+ Pradhan Mantri Bhartiya Janaushadhi Kendras (PMBJP)** — while simultaneously missing out on eligible Central & State health cover (`Ayushman Bharat PM-JAY`, `CMCHIS`, `Mahatma Jyotirao Phule Jan Arogya`, `Aarogyasri`) and rooftop solar electricity bill elimination (`PM Surya Ghar ₹78,000`).

**Why flat LLM / RAG wrappers fail dangerously on medicine bills:**
1. **Wrong-Strength & Combination Hallucinations:** Standard vector search matches `Augmentin 375` (`250mg + 125mg`) or pediatric `Augmentin DDS Suspension` (`400mg + 57mg/5ml`) to adult `625mg` tablets (`0.94` cosine similarity!), or drops the second active salt in combination pills (`Telma-AM` $\to$ `Telma 40`).
2. **Pack-Size Price Distortion:** Comparing a `15-tablet` branded strip (`₹223`) directly against a `6-tablet` generic strip (`₹57`) overstates savings unless normalized **per single tablet/ml/unit**.
3. **Cross-State Subsidy Leaks:** Recommending a Maharashtra-only health scheme to a family in Tamil Nadu erodes citizen trust.

**How `BachatSetu` solves all three deterministically:**
- **Pure-Rust `Samyama Graph` (`Apache-2.0`)** binds `25,000+` active Indian branded SKUs (distilled from `253,973` real Indian medicines) to `2,439` official PMBJP generic codes through canonical `(:BrandMedicine)-[:HAS_COMPOSITION]->(:Composition)<-[:EXACT_GENERIC]-(:JanAushadhiDrug)` edges (matching exact multi-salt set + per-salt `mg`/`mcg`/`IU` strength + dosage form family + release profile + normalized per-unit price) and locks `4,693` `myScheme.gov.in` subsidies via `(:PublicScheme)-[:APPLICABLE_IN]->(:Jurisdiction)` (`0` cross-state leaks).
- **`Sarvam Prism` (`POST /v2/systemone` · System-1 Decisions API)** runs calibrated non-generative probability verification (`exact_salt_strength_match` + `substitution_safety`) on candidate generic matches — blocking any non-identical dosage or form with `₹0` counted savings.

---

## Architecture & 7-Product Sarvam AI Integration

```mermaid
flowchart LR
    U["Citizen / Family Caregiver\n(11 Indian Languages)"]
    subgraph Input["Multimodal Indian Input Layer (Sarvam AI)"]
        DOC["Sarvam Document AI\n(/doc-ai/v1/job/parse PDF)\n+ Token Factory Gemma 4 Vision"]
        STT["Sarvam Saaras v4\n(/speech-to-text + Pharma Keyterms)"]
        LID["Mayura / Sarvam Translate\n(/text-lid + /translate)"]
    end
    subgraph Core["Deterministic + System-1 Verification Core"]
        SG["Samyama Graph (Pure Rust)\n253K Brands Scanned · 2,439 PMBJP\n4,693 myScheme (:APPLICABLE_IN)"]
        PRISM["Sarvam Prism (/v2/systemone)\nCalibrated Exact-Dosage & Safety Gate"]
    end
    subgraph Output["Actionable Regional Output (Sarvam AI)"]
        TTS["Sarvam Bulbul v4\n(/text-to-speech Regional Briefing)"]
        LLM["Sarvam 105B\n(/v1/chat/completions Doctor Checklist)"]
    end

    U -->|Bill Photo / PDF| DOC --> SG
    U -->|Regional Voice| STT --> LID --> SG
    U -->|Brand / Salt Search| SG
    SG <-->|Verify Exact Salt & mg| PRISM
    PRISM --> TTS --> U
    PRISM --> LLM --> U
```

| # | Sarvam AI Product | Exact Endpoint / Model Used in Code | Role in `BachatSetu` |
|---|---|---|---|
| **1** | **Document AI (`Sarvam Vision`)** | `POST /doc-ai/v1/job/parse` (`output_format="md"`) | Parses multi-page PDF pharmacy & household utility invoices into structured Markdown tables ([sarvam_client.py](bachatsetu/sarvam_client.py)). |
| **2** | **Saaras** | `POST /speech-to-text` (`model="saaras:v4"`, pharmaceutical `keyterms`) | Transcribes spoken Hindi, Tamil, Telugu, Marathi, Kannada, Bengali, Gujarati, Malayalam, Punjabi, Odia & Hinglish queries ([sarvam_client.py](bachatsetu/sarvam_client.py)). |
| **3** | **Sarvam Prism** | `POST /v2/systemone` (`model="sarvam-prism"`, `decisions.create`) | Calibrated System-1 probability verification (`noul` + `choice`) confirming exact salt-strength & dosage-form safety with `0` generated tokens ([sarvam_client.py](bachatsetu/sarvam_client.py)). |
| **4** | **Bulbul** | `POST /text-to-speech` (`model="bulbul:v4-flash"`, `enable_preprocessing=True`) | Speaks personalized monthly & annual ₹ savings briefings aloud in 11 Indian languages for elderly parents & low-literacy citizens ([sarvam_client.py](bachatsetu/sarvam_client.py)). |
| **5** | **Mayura / Sarvam Translate** | `POST /translate` (`mayura:v1`, `sarvam-translate:v1`) & `POST /text-lid` | Detects Indic script/language, bridges vernacular medicine mentions, and localizes savings cards ([sarvam_client.py](bachatsetu/sarvam_client.py)). |
| **6** | **Token Factory** | `POST /v2/chat/completions` (`model="gemma4"`) & `POST /v2/embeddings` (`model="embeddinggemma-2"`) | Sub-2.5s camera-photo medicine-strip & bill line-item OCR + `768-d` cross-lingual embeddings ([sarvam_client.py](bachatsetu/sarvam_client.py)). |
| **7** | **Sarvam 105B** | `POST /v1/chat/completions` (`model="sarvam-105b-conversations"`) | Generates a grounded 3-bullet *"Questions for Your Doctor & Jan Aushadhi Pharmacist"* checklist strictly constrained by verified graph facts ([sarvam_client.py](bachatsetu/sarvam_client.py)). |

---

## Quantitative Benchmark (`N = 544` Queries · Reproducible Colab Evaluation)

Full benchmark pipeline: [`scripts/colab_build_bachatsetu_kg.py`](scripts/colab_build_bachatsetu_kg.py) $\to$ [`evaluation/EVALUATION.md`](evaluation/EVALUATION.md) & [`evaluation/bachatsetu_eval_report.json`](evaluation/bachatsetu_eval_report.json).

| Evaluation Split | `BachatSetu` (`Samyama Graph` + `Sarvam` Guardrails) | Dense Multilingual Vector Top-1 (`multilingual-e5-small`) | Lexical Pharmacy Search |
|---|---:|---:|---:|
| **Split A (`N = 250`, 10 Indian languages):** Brand $\to$ Exact PMBJP Salt + Strength + Form Match | **`100.0%`** *(Median **`80.5%`** / Mean **`76.9%`** per-unit ₹ saved)* | `29.2%` | `5.2%` |
| **Split B (`N = 150`):** Adversarial Clinical Safety Traps (`60` Wrong-`mg` + `50` Missing-Combo + `40` Out-of-Domain) | **`100.0%` Safe Rejection** *(`0%` unsafe substitutions)* | `26.67%` *(cosine $\ge 0.83$ threshold; `0.0%` unconstrained)* | — |
| **Split C (`N = 144`, 37 States/UTs):** Cross-State `myScheme-4693` Subsidy Jurisdiction Validity | **`100.0%`** *(`0` cross-state leaks)* | `100.0%` *(explicit-state subset; leaks without `:APPLICABLE_IN`)* | — |

---

## Quickstart (Run Locally in 60 Seconds)

### 1. Clone & Install
```bash
git clone https://github.com/samyama-ai/bachatsetu.git
cd bachatsetu
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Your Sarvam API Key
Create a key on [Sarvam Indus Key Management](https://indus.sarvam.ai/key-management) and export it (or paste it in the web UI's `🔑 API Key` modal):
```bash
cp .env.example .env
export SARVAM_API_KEY="your_sarvam_api_key"
```

### 3. Start the Server & Run Tests
```bash
pytest -q
uvicorn app:app --host 0.0.0.0 --port 7860
```
Open **`http://localhost:7860`** in your browser.

### 4. Self-Contained Docker Build (Bundles Pure-Rust `Samyama Graph v1.18.0`)
```bash
docker build -t bachatsetu:latest .
docker run --rm -p 7860:7860 -e SARVAM_API_KEY="$SARVAM_API_KEY" bachatsetu:latest
```

---

## Public Data Sources & Clinical Disclaimer

- **PMBJP Jan Aushadhi Official Product Basket (`2,439` generic drug codes & regulated MRPs):** Pharmaceuticals & Medical Devices Bureau of India (`janaushadhi.gov.in` public price list).
- **Indian Branded Medicines (`253,973` SKUs):** Public `A-Z Indian Medicine Dataset` (`junioralive/Indian-Medicine-Dataset`).
- **Central & State Household Subsidies (`4,693` schemes across 37 jurisdictions):** Public `myScheme.gov.in` catalogue.
- **Medical Disclaimer:** `BachatSetu` is an informational price-transparency and clinical-guardrail tool, not a medical prescriber. Always confirm any brand-to-generic switch or release-profile note (`SR`/`PR`/`ER`) with a registered physician or licensed pharmacist.
