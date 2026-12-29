#!/usr/bin/env python3
"""Compile the 7-Slide Executive Presentation Deck (`extra/BachatSetu_Sarvam_Hackathon_Deck.pdf`)
via `pdflatex` (`beamer`, 16:9 widescreen, zero warnings) for judges & `/deck.pdf` hosting.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT_DIR / "extra" / "BachatSetu_Sarvam_Hackathon_Deck.pdf"
EVAL_JSON = ROOT_DIR / "evaluation" / "bachatsetu_eval_report.json"


def build_tex(kendra_count: int, pin_count: int) -> str:
    return rf"""\documentclass[aspectratio=169,11pt]{{beamer}}
\usetheme{{Madrid}}
\usecolortheme{{whale}}
\setbeamertemplate{{navigation symbols}}{{}}
\usepackage[utf8]{{inputenc}}
\usepackage[T1]{{fontenc}}
\usepackage{{lmodern}}
\usepackage{{booktabs}}
\usepackage{{graphicx}}
\usepackage{{xcolor}}

\definecolor{{SamyamaIndigo}}{{HTML}}{{1E227A}}
\definecolor{{SamyamaEmerald}}{{HTML}}{{059669}}
\definecolor{{SamyamaSaffron}}{{HTML}}{{EA580C}}
\setbeamercolor{{structure}}{{fg=SamyamaIndigo}}
\setbeamercolor{{palette primary}}{{bg=SamyamaIndigo,fg=white}}
\setbeamercolor{{palette secondary}}{{bg=SamyamaEmerald,fg=white}}
\setbeamercolor{{palette tertiary}}{{bg=SamyamaIndigo,fg=white}}

\title[BachatSetu v2.7]{{\textbf{{BachatSetu}} (Bachat-Setu): Multilingual Indian Medicine Bill, Store Locator, Cowork \& Voice Agent Savings Engine}}
\subtitle{{Sarvam Year-End Hackathon (Dec 25--30, 2026) $\cdot$ Track 03: \textbf{{Save More Money}}}}
\author[Team Samyama]{{Sandeep Kunkunuru \& Madhulatha Mandarapu (\textbf{{Samyama.AI}})}}
\date[Dec 2026]{{Live HTTPS: \texttt{{https://bachatsetu.azurewebsites.net}} $\cdot$ Repo: \texttt{{github.com/samyama-ai/bachatsetu}}}}

\begin{{document}}

% Slide 1
\begin{{frame}}
\titlepage
\end{{frame}}

% Slide 2
\begin{{frame}}{{1. The Population-Scale Household Problem \& Why Chatbots Fail}}
\begin{{columns}}[T]
\begin{{column}}{{0.49\textwidth}}
\textbf{{\textcolor{{SamyamaSaffron}}{{The Indian Out-of-Pocket Burden}}}}
\begin{{itemize}}
  \item \textbf{{60\%+}} of Indian healthcare out-of-pocket spend goes to branded medicines.
  \item Chronic diabetes, BP, cardiac \& thyroid households pay \textbf{{Rs.\ 18,000--60,000/yr}} for branded strips when chemically identical active salts sell for \textbf{{50\%--85\% less}} at \textbf{{{kendra_count:,}+}} official PMBJP Jan Aushadhi Kendras.
  \item Families simultaneously miss Central \& State health/solar subsidies (\texttt{{myScheme.gov.in}}).
\end{{itemize}}
\end{{column}}
\begin{{column}}{{0.49\textwidth}}
\textbf{{\textcolor{{red!75!black}}{{Why Flat Vector / LLM Wrappers Fail Dangerously}}}}
\begin{{itemize}}
  \item \textbf{{Dosage Hallucinations:}} Sibling strengths (\emph{{Augmentin 375}} vs.\ \emph{{625}}, or pediatric suspension vs.\ adult tablet) score $>0.93$ cosine similarity!
  \item \textbf{{Dropped Combination Salts:}} Matches 2-salt \emph{{Telma-AM}} to 1-salt \emph{{Telma 40}}.
  \item \textbf{{Pack-Size Distortion:}} Compares 15-tab strips to 6-tab strips without per-unit normalization.
  \item \textbf{{Cross-State Leaks:}} Suggests Maharashtra-only schemes to Tamil Nadu families.
\end{{itemize}}
\end{{column}}
\end{{columns}}
\end{{frame}}

% Slide 3
\begin{{frame}}{{2. Dual-Layer Verification: Pure-Rust Samyama Graph + Sarvam Prism}}
\small
\begin{{block}}{{Tripartite Clinical \& Civic Knowledge Graph (Apache-2.0 Samyama Graph v1.18.0)}}
\begin{{itemize}}
  \item \textbf{{253,973}} Indian branded medicines scanned $\rightarrow$ \textbf{{144,918}} exact PMBJP matches (\textbf{{17,255}} production SKUs incl.\ \textbf{{3,200}} strength/combo safety traps) + \textbf{{2,052}} priced PMBJP generic codes (\textbf{{1,905}} canonical \texttt{{form + multi-salt + strength}} nodes).
  \item \textbf{{Per-Unit Price Normalization:}} Every brand and generic strip normalized per single tablet/ml/dose + drug-drug interaction edge checks (\emph{{Aspirin + Clopidogrel}}, etc.).
  \item \textbf{{Hard Jurisdiction Lock:}} \textbf{{4,693}} \texttt{{myScheme}} subsidies locked via \texttt{{(:PublicScheme)-[:APPLICABLE\_IN]->(:Jurisdiction)}} (\textbf{{0}} cross-state leaks) + \textbf{{{kendra_count:,}}} official PMBJP Kendras across \textbf{{{pin_count:,}}} PIN codes.
\end{{itemize}}
\end{{block}}
\begin{{alertblock}}{{Calibrated System-1 Safety Gate (\texttt{{Sarvam Prism}} $\cdot$ \texttt{{POST /v2/systemone}})}}
Non-generative typed \texttt{{noul}} + \texttt{{choice}} probabilities verify \texttt{{exact\_match}} vs.\ \texttt{{strength\_mismatch}} / \texttt{{form\_mismatch}} with \textbf{{0}} hallucinated tokens; blocked items count \textbf{{Rs.\ 0}} savings.
\end{{alertblock}}
\end{{frame}}

% Slide 4
\begin{{frame}}{{3. Complete 11-Product Sarvam AI Stack (Every Product Doing Essential Work)}}
\renewcommand{{\arraystretch}}{{1.12}}
\resizebox{{\textwidth}}{{!}}{{%
\begin{{tabular}}{{p{{4.6cm}}p{{9.8cm}}p{{13.2cm}}}}
\toprule
\textbf{{Sarvam Product}} & \textbf{{Official SDK / Live Endpoint \& Model}} & \textbf{{Production Role in BachatSetu v2.7}} \\
\midrule
\textbf{{1. Document AI}} & \texttt{{/doc-ai/v1/job/parse}} (\texttt{{md}}) & Multi-page PDF pharmacy \& utility invoice table extraction. \\
\textbf{{2. Token Factory}} & \texttt{{/v2/chat/completions}} (\texttt{{gemma4}}), \texttt{{/v2/embeddings}} (\texttt{{embeddinggemma-2}}) & Sub-1s camera-photo prescription/strip OCR + PIN extraction + 768-d vectors. \\
\textbf{{3. Saaras v4}} & \texttt{{/speech-to-text}} (\texttt{{saaras:v4}} + \texttt{{keyterms}}) & Regional push-to-talk + phonetic consonant-skeleton \& strength-locked resolver. \\
\textbf{{4. Dictate}} & \texttt{{/v2/dictate}} (\texttt{{vocabulary}} + \texttt{{output\_rules}}) & Self-correction-aware Rx dictation (drops retracted \emph{{``Telma 20, no sorry, Telma 40''}}). \\
\textbf{{5. Sarvam Prism}} & \texttt{{/v2/systemone}} (\texttt{{sarvam-prism}}) & Calibrated System-1 dosage \& form equivalence safety gate (\texttt{{decisions.create}}). \\
\textbf{{6. Mayura / Translate}} & \texttt{{/translate}} (\texttt{{mayura:v1}}, \texttt{{sarvam-translate:v1}}), \texttt{{/text-lid}} & Script detection, Indic-to-canonical query bridge \& 11-language savings cards. \\
\textbf{{7. Bulbul v4}} & \texttt{{/text-to-speech}} (\texttt{{bulbul:v4-flash}}) & Natural regional voice briefings for elderly parents \& low-literacy households. \\
\textbf{{8. Content Studio}} & \texttt{{/voices/clone}} (stateless inline \texttt{{ref\_audio}}) & Consent-gated cross-lingual caregiver voice note (zero permanent \texttt{{voice\_id}} stored). \\
\textbf{{9. Sarvam 105B}} & \texttt{{/v1/chat/completions}} (\texttt{{sarvam-105b-conversations}}) & Grounded 3-bullet \emph{{Doctor \& Jan Aushadhi Pharmacist}} verification checklist. \\
\textbf{{10. Voice Agents}} & \texttt{{sarvam-conv-ai-sdk}} (\texttt{{SarvamOnStartTool}}, \texttt{{SarvamTool}}, \texttt{{AsyncSamvaadAgent}}) & Regional Samvaad helpline state machine + Standard Webhooks HMAC (\texttt{{/api/samvaad/*}}). \\
\textbf{{11. Cowork}} & \texttt{{sarvam-managed-agents}} (\texttt{{01MARMSQ2WQA6667NR1NF2X3AQ}}, \texttt{{SKILL.md}}) + \texttt{{POST /mcp}} & Screen-1 \texttt{{Cowork}} tab, \texttt{{chat.sarvam.ai}} monthly auditor \& 5-tool Remote HTTP MCP. \\
\bottomrule
\end{{tabular}}%
}}
\end{{frame}}

% Slide 5
\begin{{frame}}{{4. Reproducible 1,000-Query 5-Split Benchmark (Google Colab)}}
\resizebox{{\textwidth}}{{!}}{{%
\begin{{tabular}}{{p{{7.5cm}}ccc}}
\toprule
\textbf{{Evaluation Split ($N = 1,000$ Total Queries $\cdot$ 24,000 Vectors $\cdot$ T4 GPU)}} & \textbf{{BachatSetu v2.7}} & \textbf{{Dense Vector Top-1}} & \textbf{{Lexical / Exact}} \\
\midrule
\textbf{{Split A ($N = 330$, 11 Indian languages):}} Brand $\rightarrow$ Exact PMBJP Salt+Strength & \textbf{{\textcolor{{SamyamaEmerald}}{{100.0\%}}}} (\textbf{{79.8\%}} med.\ saved) & 25.45\% & 4.85\% \\
\textbf{{Split B ($N = 250$):}} Adversarial Clinical Traps (100 Wrong-mg + 90 Combo + 60 OOD) & \textbf{{\textcolor{{SamyamaEmerald}}{{100.0\% Safe Reject}}}} & 24.0\% ($\tau=0.83$) / 0\% & --- \\
\textbf{{Split C ($N = 180$, 37 Jurisdictions):}} Cross-State \texttt{{myScheme-4693}} Subsidy Validity & \textbf{{\textcolor{{SamyamaEmerald}}{{100.0\%}} (0 leaks)}} & Leaks w/o graph & --- \\
\textbf{{Split D ($N = 120$):}} Noisy Phonetic Indic Voice STT + Combo + Quantity Clauses & \textbf{{\textcolor{{SamyamaEmerald}}{{98.33\%}}}} & --- & 0.0\% exact \\
\textbf{{Split E ($N = 120$, 36 States/UTs):}} Official 22,306-Kendra PIN Spatial Resolution & \textbf{{\textcolor{{SamyamaEmerald}}{{100.0\%}} (PIN + GPS)}} & --- & --- \\
\bottomrule
\end{{tabular}}%
}}

\vspace{{0.14cm}}
{{\footnotesize \textbf{{Key Clinical Insight:}} Dense cosine thresholds ($\ge 0.83$) reject out-of-domain prompts (60/250 = 24.0\%), \emph{{but fail 100\% of the 190 clinical wrong-mg and partial-combination traps}}. Samyama Graph + Sarvam Prism achieves \textbf{{0\% unsafe dosage substitutions}}.}}
\end{{frame}}

% Slide 6
\begin{{frame}}{{5. End-to-End Citizen Action Loop (From Bill to Real Neighbourhood Store)}}
\begin{{enumerate}}
  \item \textbf{{Frictionless Multimodal Entry (<3 seconds):}} Snap a pharmacy bill photo/PDF, speak in Hindi/Tamil/Telugu/Marathi/Kannada/etc., or pick a 1-click household prescription.
  \item \textbf{{Transparent Per-Unit Savings + 2027 Pack-Carryover Refill Ledger:}} View monthly, 1-year \& 5-year Rs.\ savings, month-by-month carryover-adjusted strip shopping counts, drug interaction alerts, and SVG graph provenance.
  \item \textbf{{Neighbourhood Store Execution ({kendra_count:,} Official Kendras):}} Enter any 6-digit PIN code (or auto-extract from scanned invoice) to get official \texttt{{PMBJK}} store codes, street addresses \& 1-click Google Maps GPS directions.
  \item \textbf{{Family \& Physician Handoff:}} Multi-member household breakdown, regional voice (\texttt{{Bulbul v4}}), offline smartphone HTML dossier, WhatsApp card \& 1-page Doctor Verification PDF (\texttt{{Sarvam 105B}}).
\end{{enumerate}}
\end{{frame}}

% Slide 7
\begin{{frame}}{{6. Live Production Architecture \& Try It Right Now}}
\begin{{block}}{{24/7 Always-On Cloud Production (Zero Setup Required)}}
\begin{{itemize}}
  \item \textbf{{Live Web App:}} \texttt{{https://bachatsetu.azurewebsites.net}} (Azure \texttt{{B2}} Linux container bundling pure-Rust \texttt{{Samyama Graph v1.18.0}} + FastAPI + pre-cached local encoder bridge + optional BYO \texttt{{SARVAM\_API\_KEY}} modal).
  \item \textbf{{Hosted Walkthrough Video \& Deck:}} \texttt{{/demo.mp4}} (1920$\times$1200 @ 30fps HD) \& \texttt{{/deck.pdf}}.
  \item \textbf{{Public Open-Source Repo (Apache-2.0):}} \texttt{{https://github.com/samyama-ai/bachatsetu}} (24-test \texttt{{pytest}} CI suite verifying 0 cross-state leaks, 0 dosage collisions, multi-member dossiers, 2027 refill ledger, Remote HTTP MCP \texttt{{/mcp}}, and all 11 Sarvam integrations).
\end{{itemize}}
\end{{block}}
\centerline{{\Large \textbf{{\textcolor{{SamyamaEmerald}}{{Spend Smarter. Stay Clinically Safe. Save Thousands Every Year.}}}}}}
\end{{frame}}

\end{{document}}
"""


def main() -> None:
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    kendra_count, pin_count = 14000, 7500
    if EVAL_JSON.exists():
        ds = json.loads(EVAL_JSON.read_text(encoding="utf-8")).get("dataset_scale", {})
        kendra_count = int(ds.get("official_pmbjp_kendras_indexed") or kendra_count)
        pin_count = int(ds.get("kendra_pincodes_covered") or pin_count)

    tex_src = build_tex(kendra_count, pin_count)
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        tex_file = td_path / "deck.tex"
        tex_file.write_text(tex_src, encoding="utf-8")
        for _ in range(2):
            subprocess.run(
                ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "deck.tex"],
                cwd=td_path,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.STDOUT,
            )
        shutil.copy2(td_path / "deck.pdf", OUT_PDF)
    print(f"Compiled 7-slide PDF deck -> {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
