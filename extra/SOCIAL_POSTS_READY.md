# Ready-to-Publish Social Posts for `BachatSetu` (`#SarvamYearEndHackathon`)

*Attach [`extra/bachatsetu-walkthrough.mp4`](bachatsetu-walkthrough.mp4) (`1920x1200 @ 30fps`, `21.7s`), then paste the published URL into `https://www.sarvam.ai/year-end-hackathon` ("Add a social post") for `+4` points per post (up to `5` posts/day).*

---

## Post 1 — X / Twitter (Concise Consumer + Clinical Safety Hook)

Over 60% of Indian healthcare out-of-pocket spend goes to branded medicines when identical active salts sell for 50–85% less at 22,306 official Jan Aushadhi Kendras.

Day 1 of #SarvamYearEndHackathon: we built **BachatSetu (बचत-सेतु)** — snap or speak any medicine or power bill in 11 Indian languages & uncover salt-verified savings safely (0 wrong-mg hallucinations!).

Wired 9 @SarvamAI APIs + pure-Rust Samyama Graph:
- Document AI + Gemma 4 Vision: PDF & photo bill OCR
- Saaras v4 + Dictate: regional voice & self-correction Rx JSON
- Sarvam Prism: calibrated System-1 dosage safety gate
- Mayura, Sarvam's latest TTS & stateless Voice Cloning + Sarvam 105B

Live: https://bachatsetu.azurewebsites.net
Code: https://github.com/samyama-ai/bachatsetu
@SarvamForDevs

---

## Post 2 — LinkedIn (Deep Engineering + Quantitative Benchmark Post)

Why do standard AI chatbots fail dangerously on Indian pharmacy bills?

Because sibling drug strengths (`Augmentin 375` vs `625`, or pediatric suspension vs adult tablets) have `>0.93` cosine similarity in dense vector space, combination pills lose their second active salt (`Telma-AM` → `Telma 40`), and 15-tablet strips get compared directly against 6-tablet strips without per-tablet price normalization.

For the **Sarvam AI Year-End Hackathon (Track 03: Save More Money)**, Madhulatha Mandarapu and I built **BachatSetu (`बचत-सेतु`)** — an open-source (`Apache-2.0`) multilingual Indian medicine bill, neighbourhood store locator, and household subsidy savings engine:

- **Population-Scale Public Data in Pure-Rust Samyama Graph:** `253,973` Indian branded medicines scanned → `2,052` priced official PMBJP Jan Aushadhi generic codes, **`22,306` official Jan Aushadhi Kendra stores across `9,016` Indian PIN codes** (with 1-click Google Maps), and **`4,693` state-locked `myScheme` household health & rooftop-solar subsidies** (`0` cross-state leaks).
- **Dual-Layer Clinical Guardrail:** Every substitution must pass deterministic canonical multi-salt + strength + dosage-form graph edges **and** **Sarvam Prism** (`/v2/systemone`) calibrated System-1 probability verification (`100%` safe rejection across `250` adversarial clinical traps in our `1,000`-query 5-split benchmark).
- **9 Live Sarvam AI Products Working Together:** Document AI (`/doc-ai/v1/job/parse`), Token Factory (`gemma4` Vision & `embeddinggemma-2`), Saaras v4, Sarvam Dictate (dropping spoken self-corrections like *"Telma 20, no sorry, Telma 40"*), Sarvam Prism, Mayura / Translate, Sarvam's latest TTS, stateless consent-gated Caregiver Voice Cloning (`/voices/clone`), and Sarvam 105B.

Try it live (zero setup): https://bachatsetu.azurewebsites.net
 Walkthrough video: https://bachatsetu.azurewebsites.net/demo.mp4
Open-source repo: https://github.com/samyama-ai/bachatsetu

@SarvamAI @SarvamForDevs #SarvamYearEndHackathon #DigitalPublicGoods #JanAushadhi #IndianAI #KnowledgeGraphs
