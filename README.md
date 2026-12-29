# BachatSetu (`बचत-सेतु`) v2.7 — Multilingual Multi-Member Family Medicine Bill, 22,306-Kendra Store Locator, Cowork & Voice Agent Savings Engine

> **Sarvam Year-End Hackathon (`Dec 25 – 30, 2026`) · Track 03: `Save More Money` (2027 New Year Resolution)**  
> *Snap or speak any Indian medicine bill or household expense — uncover salt-exact government **PMBJP Jan Aushadhi** generic savings (`2,052` priced official codes vs. `253,973` Indian brands), a carryover-aware **2027 Monthly Refill Pack Ledger**, nearest official **Jan Aushadhi Kendra** stores by 6-digit PIN (`22,306` stores across `9,016` PIN codes), clinical drug-interaction alerts, and state-verified **`myScheme`** household subsidies (`4,693` schemes), spoken back in your language.*

- **Live 24/7 HTTPS App (Zero Sign-Up):** [`https://bachatsetu.azurewebsites.net`](https://bachatsetu.azurewebsites.net)
- **🎬 2-Minute Bulbul-Narrated HD Product Walkthrough Video (1920×1200 @ 30fps MP4 + Audio):** [`https://bachatsetu.azurewebsites.net/demo.mp4`](https://bachatsetu.azurewebsites.net/demo.mp4) · [GitHub Raw MP4](https://github.com/samyama-ai/bachatsetu/raw/main/extra/bachatsetu-walkthrough.mp4)
- **📑 Hosted 7-Slide Presentation Deck (PDF):** [`https://bachatsetu.azurewebsites.net/deck.pdf`](https://bachatsetu.azurewebsites.net/deck.pdf) ([`extra/BachatSetu_Sarvam_Hackathon_Deck.pdf`](extra/BachatSetu_Sarvam_Hackathon_Deck.pdf))
- **🤖 Remote Streamable HTTP MCP Endpoint (Sarvam Cowork):** `https://bachatsetu.azurewebsites.net/mcp` ([`docs/cowork.md`](docs/cowork.md)) · **Samvaad Helpline Guide:** [`docs/voice-agent.md`](docs/voice-agent.md)
- **Team:** **`Samyama`** (Sandeep Kunkunuru & Madhulatha Mandarapu · [Samyama.AI](https://samyama.ai)) · **License:** Apache-2.0

<p align="center">
  <a href="https://bachatsetu.azurewebsites.net">
    <img src="extra/bachatsetu-preview.gif" alt="BachatSetu Live Walkthrough Preview" width="900">
  </a>
</p>

---

## 2-Minute Guided Tour (Zero Sign-Up Required)

Open **[`https://bachatsetu.azurewebsites.net`](https://bachatsetu.azurewebsites.net)** — a live server-side `SARVAM_API_KEY` and `SARVAM_AGENT_KEY` are pre-configured so every feature works immediately in your browser:

1. **Instant Family Prescription + Multi-Member Breakdown + 2027 Refill Ledger (`15s`):** The page loads a real Delhi chronic diabetes & hypertension family bill (`PIN 110001`, split across `Father (72)` and `Mother (68)`). Inspect the verified monthly drop (`₹1,481 → ₹197`, **86.7% off**), the **👨‍👩‍👧‍👦 Multi-Member Household Prescription Breakdown**, the **Carryover-Aware 2027 Monthly Kendra Pack Schedule**, nearby `PMBJK` stores with Google Maps GPS links, and `1-click Offline HTML Dossier / .ics / CSV / WhatsApp / Doctor PDF` exports.
2. **Clinical Safety Guardrail & Multi-Drug Interaction Check (`20s`):** Click preset **`🛡️ Clinical Safety Guardrail + Interaction Check (Chennai · PIN 600004)`**. Notice `Ecosprin 75 + Clopilet 75` triggers an active-salt bleeding-monitor advisory while `Augmentin DDS Pediatric Suspension` is **blocked (`₹0` savings counted)** rather than unsafely matched to an adult tablet.
3. **Regional Voice Round-Trip & `Dictate` Self-Correction (`25s`):** Click the **`🎙️ Voice`** tab on Screen 1 → click **`🩺 Sarvam Dictate Self-Correction Demo`** (*"Write Telma 20, no sorry, Telma 40 thirty tablets..."* — watch retracted `20mg` get safely dropped!), or tap any Tamil/Hindi/Telugu/Marathi **`Bulbul → Saaras`** voice chip and click **`🔊 Speak in Selected Language (Bulbul)`** or **`👨‍👩‍👧 Caregiver Voice (Clone)`**.
4. **Photo & Multi-Page PDF Pharmacy Invoice Scan (`25s`):** Click the **`📸 Bill / PDF`** tab → click **`📑 1-Click PDF Invoice Demo (Sarvam Document AI)`** (`/doc-ai/v1/job/parse` on [`/sample_invoice.pdf`](https://bachatsetu.azurewebsites.net/sample_invoice.pdf)) or **`✨ 1-Click Photo Scan Demo (Token Factory Gemma 4 Vision)`**.
5. **Deployed `Cowork` Managed Agent & `Voice Agents` (`Samvaad`) Helpline (`35s`):** Click the **`🤖 Cowork`** tab right on Screen 1 → click **`🤖 Run Live Sarvam Cowork Monthly Audit →`** to watch deployed Indus Cowork Agent `01MARMSQ2WQA6667NR1NF2X3AQ` (`v5`) call `https://bachatsetu.azurewebsites.net/mcp` server-to-server, then click **`📞 Open Samvaad Helpline`** to mint a live zero-key `wss://apps.sarvam.ai/...` call session (`BachatSetu--27d62cec-b603`).

---

## Judge & Reviewer Verification Map (5 Rubric Dimensions)

| Rubric Dimension | How `BachatSetu` v2.7 Delivers & Where to Verify | Key Files & Live Endpoints |
|---|---|---|
| **1. Does it work?** *(End-to-end usable from start to finish)* | 24/7 Azure Linux container bundling pure-Rust **`Samyama Graph v1.18.0`**, pre-warmed local encoder, live server-side Sarvam keys + optional BYO `X-Sarvam-Api-Key` modal, and **24/24 passing E2E `pytest` invariants** (`0` broken routes). | Live: [`/healthz`](https://bachatsetu.azurewebsites.net/healthz), [`/mcp`](https://bachatsetu.azurewebsites.net/mcp) · Tests: [`tests/test_bachatsetu_e2e.py`](tests/test_bachatsetu_e2e.py) |
| **2. Sarvam depth** *(Sarvam at the heart of the architecture)* | **All 11 official Sarvam AI products** do essential, non-cosmetic clinical & multimodal work across input (`Document AI`, `Token Factory`, `Saaras`, `Dictate`, `Mayura / Sarvam Translate`), verification (`Sarvam Prism`), agentic execution (`Cowork`, `Voice Agents`), and output (`Bulbul`, `Content Studio`, `Sarvam 105B`). | [`bachatsetu/sarvam_client.py`](bachatsetu/sarvam_client.py), [`bachatsetu/cowork_agent.py`](bachatsetu/cowork_agent.py), [`bachatsetu/samvaad_voice_agent.py`](bachatsetu/samvaad_voice_agent.py) |
| **3. Usefulness** *(Track 03: Save More Money / 2027 Resolution)* | Tackles India's #1 household out-of-pocket burden (multi-generational chronic medicines + missed state/solar subsidies) using **`253,973` real Indian brands**, **`2,052` priced PMBJP generics**, **`22,306` PIN-indexed government Kendras**, **`4,693` state-locked `myScheme` subsidies**, **Multi-Member Household Rx Attribution**, a **2027 Carryover-Aware Pack Refill Ledger**, offline smartphone HTML dossiers, and `.ics` refill reminders. | [`bachatsetu/graph_engine.py`](bachatsetu/graph_engine.py), [`bachatsetu/family_dossier.py`](bachatsetu/family_dossier.py), [`bachatsetu/refill_ledger.py`](bachatsetu/refill_ledger.py) |
| **4. Originality** *(Fresh technical & product Synthesis)* | First **Dual-Layer Deterministic Property-Graph + System-1 Calibrated Probability (`Sarvam Prism`)** clinical price-transparency engine with **phonetic consonant-skeleton Indic STT recovery**, **carryover-aware integer strip simulation**, and **zero-retention consent-gated caregiver voice notes** for elderly parents. | [`bachatsetu/pharma_canonical.py`](bachatsetu/pharma_canonical.py), [`evaluation/EVALUATION.md`](evaluation/EVALUATION.md), [`scripts/colab_gpu_v3_full_benchmark.py`](scripts/colab_gpu_v3_full_benchmark.py) |
| **5. Polish** *(Clear UX, mobile-ready, README, video & deck)* | Responsive 4-tab Screen-1 consumer UI (`390px` mobile to `1440px` desktop), interactive SVG tripartite graph topology, 1-page print-CSS Doctor & Pharmacist PDF sheet, `1920×1200 @ 30fps` HD video, 7-slide Beamer deck, and dedicated [`docs/cowork.md`](docs/cowork.md) & [`docs/voice-agent.md`](docs/voice-agent.md) guides. | [`bachatsetu/ui_template.py`](bachatsetu/ui_template.py), [`/demo.mp4`](https://bachatsetu.azurewebsites.net/demo.mp4), [`/deck.pdf`](https://bachatsetu.azurewebsites.net/deck.pdf) |

---

## Why `BachatSetu`? (The Population-Scale Indian Household Problem)

Over **60% of out-of-pocket healthcare spending in India** goes toward branded prescription medicines. Families managing chronic diabetes, hypertension, thyroid, cardiac, and respiratory conditions routinely pay **₹1,500 – ₹5,000/month** (`₹18,000 – ₹60,000/year`) for branded strips when **chemically identical active pharmaceutical salts** are sold at **50% – 85% lower government-regulated prices** across **22,306 Pradhan Mantri Bhartiya Janaushadhi Kendras (PMBJP)** — while simultaneously missing out on eligible Central & State health cover (`Ayushman Bharat PM-JAY`, `CMCHIS`, `Mahatma Jyotirao Phule Jan Arogya`, `Aarogyasri`) and rooftop solar electricity bill elimination (`PM Surya Ghar ₹78,000`).

**Why flat LLM / RAG wrappers fail dangerously on medicine bills:**
1. **Wrong-Strength & Combination Hallucinations:** Standard vector search matches `Augmentin 375` (`250mg + 125mg`) or pediatric `Augmentin DDS Suspension` (`400mg + 57mg/5ml`) to adult `625mg` tablets (`0.94` cosine similarity!), or drops the second active salt in combination pills (`Telma-AM` $\to$ `Telma 40`).
2. **Pack-Size & Multi-Strip Invoice Price Distortion:** Comparing a `15-tablet` branded strip (`₹223`) directly against a `6-tablet` generic strip (`₹57`), or ignoring month-to-month tablet carryover on `14`-tablet strips (`Ecosprin 75`), distorts real pharmacy counter outlays unless normalized per unit **and** simulated in integer packs.
3. **Cross-State Subsidy Leaks:** Recommending a Maharashtra-only health scheme to a family in Tamil Nadu erodes citizen trust.

**How `BachatSetu` v2.6 solves all three deterministically:**
- **Pure-Rust `Samyama Graph` (`Apache-2.0`, `v1.18.0`)** binds `17,255` active Indian branded SKUs (distilled from `253,973` real Indian medicines, where `144,918` map to an exact PMBJP generic) to `2,052` priced official PMBJP generic codes (`1,905` canonical formulations) through `(:BrandMedicine)-[:HAS_COMPOSITION]->(:Composition)<-[:EXACT_GENERIC]-(:JanAushadhiDrug)` edges (matching exact multi-salt set + per-salt `mg`/`mcg`/`IU`/`million spores` strength + dosage form family + release profile + normalized per-unit price), indexes `22,306` official PMBJP Jan Aushadhi Kendra pharmacies across `9,016` Indian PIN codes, and locks `4,693` `myScheme.gov.in` subsidies via `(:PublicScheme)-[:APPLICABLE_IN]->(:Jurisdiction)` (`0` cross-state leaks).
- **`Sarvam Prism` (`POST /v2/systemone` · System-1 Decisions API)** runs calibrated non-generative probability verification (`exact_salt_strength_match` + `substitution_safety`) on candidate generic matches — blocking any non-identical dosage or form with `₹0` counted savings.

---

## Architecture & Complete 11-Product Sarvam AI Integration

```mermaid
flowchart LR
    U["Citizen / Family Caregiver\n(11 Indian Languages)"]
    subgraph Input["Multimodal Indian Input Layer (Sarvam AI)"]
        DOC["Document AI (/doc-ai/v1/job/parse PDF)\n+ Token Factory (gemma4 Vision\n& embeddinggemma-2 768-d)"]
        STT["Saaras (saaras:v4 /speech-to-text)\n+ Dictate (/v2/dictate\nSelf-Correction Rx JSON)"]
        LID["Mayura / Sarvam Translate\n(/text-lid + /translate)"]
    end
    subgraph Core["Deterministic + System-1 Verification Core"]
        SG["Samyama Graph v1.18.0 (Pure Rust)\n253K Brands Scanned · 2,052 PMBJP\n22,306 Kendras · 4,693 myScheme"]
        PRISM["Sarvam Prism (/v2/systemone)\nCalibrated Exact-Dosage & Safety Gate"]
    end
    subgraph Agents["Autonomous Deployed Sarvam Agents"]
        CW["Cowork (chat.sarvam.ai)\nAgent 01MARMSQ2WQA6667NR1NF2X3AQ v5\n+ Skill SKILL.md + HTTP POST /mcp"]
        VA["Voice Agents (Samvaad)\nApp BachatSetu--27d62cec-b603\nwss:// Call URL + Webhook HMAC"]
    end
    subgraph Output["Actionable Regional Output & Habit Loop"]
        TTS["Bulbul (/text-to-speech)\n+ Content Studio (/voices/clone\nConsent-Gated Caregiver Voice)"]
        LLM["Sarvam 105B\n(/v1/chat/completions Doctor Checklist)"]
        ACT["2027 Pack-Carryover Refill Ledger\n+ PIN Kendra Maps + .ics / PDF / WhatsApp"]
    end

    U -->|Bill Photo / PDF| DOC --> SG
    U -->|Regional Voice / Dictation| STT --> LID --> SG
    U <-->|Phone / Web Helpline| VA <--> SG
    U <-->|Monthly Refill Audit| CW <-->|Streamable HTTP /mcp| SG
    SG <-->|Verify Exact Salt & mg| PRISM
    PRISM --> TTS --> U
    PRISM --> LLM --> ACT --> U
```

| # | Sarvam AI Product | Exact SDK / Deployed ID / Endpoint Used in Code | Production Role in `BachatSetu` v2.6 |
|---|---|---|---|
| **1** | **Document AI** | `POST /doc-ai/v1/job/parse` (`sarvam-vision`, `output_format="md"`) | Parses multi-page PDF pharmacy & household utility invoices into structured Markdown tables ([`sarvam_client.py`](bachatsetu/sarvam_client.py)). |
| **2** | **Saaras** | `POST /speech-to-text` (`model="saaras:v4"`, pharmaceutical `keyterms`) | Transcribes spoken Hindi, Tamil, Telugu, Marathi, Kannada, Bengali, Gujarati, Malayalam, Punjabi, Odia & Hinglish queries ([`sarvam_client.py`](bachatsetu/sarvam_client.py)). |
| **3** | **Dictate** | `POST /v2/dictate` (`client.dictate.transcribe`, pharma `vocabulary` + `sounds_like` + JSON `output_rules`) | Self-correction-aware prescription dictation — drops retracted dosages (*"Telma 20, no sorry, Telma 40"*) and emits clean structured JSON ([`sarvam_client.py`](bachatsetu/sarvam_client.py)). |
| **4** | **Sarvam Prism** | `POST /v2/systemone` (`model="sarvam-prism"`, `decisions.create`) | Calibrated System-1 probability verification (`noul` + `choice`) confirming exact salt-strength & dosage-form safety with `0` generated tokens ([`sarvam_client.py`](bachatsetu/sarvam_client.py)). |
| **5** | **Bulbul** | `POST /text-to-speech` (`model="bulbul:v4-flash"`, `enable_preprocessing=True`) | Speaks personalized monthly & annual ₹ savings briefings aloud in 11 Indian languages for elderly parents & low-literacy citizens ([`sarvam_client.py`](bachatsetu/sarvam_client.py)). |
| **6** | **Content Studio** | `POST /voices/clone` (`client.voice_cloning.convert` stateless inline `ref_audio`) | Consent-gated cross-lingual caregiver voice note — speaks verified regional-language savings in an adult child's familiar voice with zero permanent `voice_id` retention ([`sarvam_client.py`](bachatsetu/sarvam_client.py)). |
| **7** | **Mayura / Sarvam Translate** | `POST /translate` (`mayura:v1`, `sarvam-translate:v1`) & `POST /text-lid` | Detects Indic script/language, bridges vernacular medicine mentions, and localizes savings cards ([`sarvam_client.py`](bachatsetu/sarvam_client.py)). |
| **8** | **Token Factory** | `POST /v2/chat/completions` (`model="gemma4"`) & `POST /v2/embeddings` (`model="embeddinggemma-2"`) | Sub-1.5s camera-photo medicine-strip & bill line-item + PIN OCR + `768-d` cross-lingual embeddings ([`sarvam_client.py`](bachatsetu/sarvam_client.py)). |
| **9** | **Sarvam 105B** | `POST /v1/chat/completions` (`model="sarvam-105b-conversations"`) | Generates a grounded 3-bullet *"Questions for Your Doctor & Jan Aushadhi Pharmacist"* checklist strictly constrained by verified graph facts ([`sarvam_client.py`](bachatsetu/sarvam_client.py)). |
| **10** | **Voice Agents** | Deployed Samvaad App `BachatSetu--27d62cec-b603` (`POST /api/samvaad/call-url` → `wss://apps.sarvam.ai/...`) + `sarvam-conv-ai-sdk` (`SarvamOnStartTool`, `SarvamTool`, `SarvamOnEndTool`) & HMAC `/api/samvaad/webhook` | Powers live 11-language Jan Aushadhi voice helpline calls with zero client key exposure, 25 pharma `speech_hotwords`, mid-call `/api/samvaad/verify-medicine`, and Standard Webhooks HMAC-SHA256 ([`docs/voice-agent.md`](docs/voice-agent.md), [`samvaad_voice_agent.py`](bachatsetu/samvaad_voice_agent.py)). |
| **11** | **Cowork** | Deployed Cowork Agent `01MARMSQ2WQA6667NR1NF2X3AQ` (`v5` on `https://chat.sarvam.ai`, `sarvam-managed-agents` sessions + `/v1/conversations` & `/v1/responses`) + Custom MCP App `01MATSA0E74357CPV6TC5N4DMS` (`POST /mcp`, 5 tools) + Workspace Skill `01MARMSPJEPC7P598JYDPWYXNG` ([`cowork/SKILL.md`](cowork/SKILL.md)) | Screen-1 **`🤖 Cowork`** tab & scheduled monthly household auditor invoking `verify_medicine_basket`, `find_jan_aushadhi_kendras`, `match_household_subsidies`, `plan_annual_refill_ledger`, and `compare_family_member_prescriptions` server-to-server over Streamable HTTP MCP ([`docs/cowork.md`](docs/cowork.md), [`cowork_agent.py`](bachatsetu/cowork_agent.py)). |

---

## Per-Service Resilience, Circuit Breakers, Clinical Safety & Privacy

- **Fail-Closed Zero-Rupee Clinical Safety Gate:** Any strength mismatch (`250mg` vs `500mg`), missing combination salt (`Telma-AM` vs `Telma 40`), pediatric-vs-adult dosage form mismatch, or `Sarvam Prism` System-1 non-equivalence verdict fails closed to `SAFETY_BLOCKED` with **`₹0.00` generic savings counted** across totals, voice summaries, Cowork reports, and the 2027 Refill Ledger.
- **3-Tier `Cowork` Execution Circuit Breaker:** `POST /api/cowork/audit` attempts (1) official `SarvamManagedAgents` session streaming against deployed agent `01MARMSQ2WQA6667NR1NF2X3AQ`, (2) direct `POST https://chat.sarvam.ai/v1/conversations` + `/v1/responses` (`x-panja-origin: managed_agents`) SSE fallback, and (3) deterministic `cowork/SKILL.md`-guided local graph execution so offline CI and rate-limited environments never `500`.
- **Content-Addressed SQLite API Cache & BYO Key Header:** `SarvamGateway` caches deterministic `Prism`, `Translate`, and `Bulbul` responses in SQLite and accepts `X-Sarvam-Api-Key` from the UI modal so judges can test with either the live server key or their own Indus key.
- **Zero-Retention Consent-Gated Voice Cloning & PII-Scrubbed Kendra Index:** `POST /api/caregiver-voice-clone` enforces HTTP `400` unless explicit self-voice consent is confirmed and passes inline `ref_audio` statelessly (zero stored `voice_id`). All `22,306` PMBJP Kendra records omit personal storekeeper phone numbers and individual names, retaining only official `PMBJK` codes, street addresses, PIN codes, districts, states, and GPS links.

---

## Quantitative Benchmark (`N = 1,000` Queries · Reproducible 5-Split Google Colab GPU Evaluation)

Full benchmark pipeline: [`scripts/colab_gpu_v3_full_benchmark.py`](scripts/colab_gpu_v3_full_benchmark.py) $\to$ [`evaluation/EVALUATION.md`](evaluation/EVALUATION.md) & [`evaluation/bachatsetu_eval_report.json`](evaluation/bachatsetu_eval_report.json) (executed on **Google Colab NVIDIA `Tesla T4 (sm_75)` GPU** using `torch.float16` Tensor Cores — encoding all `24,000` `384-d` `float16` vectors in **`30.51s`**, covering **100%** of all `17,255` indexed Indian brands + `2,052` PMBJP generics + `4,693` `myScheme` subsidies).

| Evaluation Split | `BachatSetu` v2.6 (`Samyama Graph` + `Sarvam` Guardrails) | Dense Multilingual Vector Top-1 (`multilingual-e5-small`) | Lexical / Exact Baseline |
|---|---:|---:|---:|
| **Split A (`N = 330`, all 11 supported Indian languages):** Brand $\to$ Exact PMBJP Salt + Strength + Form Match | **`100.0%`** *(Median **`79.8%`** / Mean **`76.0%`** per-unit ₹ saved)* | `25.45%` | `4.85%` |
| **Split B (`N = 250`):** Adversarial Clinical Safety Traps (`100` Wrong-`mg` + `90` Missing-Combo + `60` Multilingual OOD) | **`100.0%` Safe Rejection** *(`0%` unsafe substitutions)* | `24.0%` *(cosine $\ge 0.83$ threshold; `0.0%` unconstrained)* | — |
| **Split C (`N = 180`, 37 Jurisdictions):** Cross-State `myScheme-4693` Subsidy Jurisdiction Validity | **`100.0%`** *(`0` cross-state leaks)* | Leaks without `:APPLICABLE_IN` | — |
| **Split D (`N = 120`):** Noisy Phonetic Indic Voice STT + Single-Letter Combo + Pack-Quantity Clauses | **`98.33%`** *(Phonetic Consonant-Skeleton + Strength & Combo Lock)* | — | `0.0%` *(Exact String)* |
| **Split E (`N = 120`, 36 States/UTs):** Official `22,306`-Kendra 6-Digit PIN Spatial Resolution | **`100.0%`** *(Exact `PMBJK` Code + GPS Maps)* | — | — |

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

### 3. Run the 24-Test Clinical, Multi-Member, Refill-Ledger, MCP & Agent Invariant Suite + Start Server
```bash
pytest -v
uvicorn app:app --host 0.0.0.0 --port 7860
```
Open **`http://localhost:7860`** in your browser.

### 4. Self-Contained Docker Build (Bundles Pure-Rust `Samyama Graph v1.18.0`)
```bash
docker build -t bachatsetu:v2.7.0 .
docker run --rm -p 7860:7860 -e SARVAM_API_KEY="$SARVAM_API_KEY" bachatsetu:v2.7.0
```

---

## Public Data Sources & Medical Disclaimer

- **PMBJP Jan Aushadhi Official Product Basket (`2,052` priced generic drug codes) & Store Directory (`22,306` Kendras across `9,016` PIN codes):** Pharmaceuticals & Medical Devices Bureau of India (`janaushadhi.gov.in`).
- **Indian Branded Medicines (`253,973` SKUs):** Public `A-Z Indian Medicine Dataset` (`junioralive/Indian-Medicine-Dataset`).
- **Central & State Household Subsidies (`4,693` schemes across 37 jurisdictions):** Public `myScheme.gov.in` catalogue.
- **Medical Disclaimer:** `BachatSetu` is an informational price-transparency and clinical-guardrail tool, not a medical prescriber. Always confirm any brand-to-generic switch or release-profile note (`SR`/`PR`/`ER`) with a registered physician or licensed pharmacist.
