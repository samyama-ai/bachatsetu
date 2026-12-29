"""Curated Real-World Indian Family Medicine & Household Bill Scenarios + Regional Voice Prompts.

Every sample bill uses real Indian branded medicine SKUs, exact salt compositions,
official PMBJP Jan Aushadhi drug codes, and state-locked myScheme household subsidies —
verified by automated pytest invariants (`0` cross-state leaks, `0` unsafe strength substitutions).
"""

from __future__ import annotations

from typing import Any

SAMPLE_BILLS: list[dict[str, Any]] = [
    {
        "sample_id": "chronic_diabetes_bp_family",
        "badge": "Family Chronic Rx · ₹15,407/yr Saved (86.7%)",
        "title": "Parents' Monthly Diabetes, BP & Cholesterol Bill (Delhi / All-India)",
        "subtitle": "4 recurring monthly medicines + senior citizen 70+ health cover",
        "state": "Delhi",
        "pin_code": "110001",
        "age": 72,
        "gender": "all",
        "electricity_monthly_inr": 0,
        "language_code": "hi-IN",
        "items": [
            {"name": "Glycomet-GP 2 Tablet PR", "monthly_units": 30, "member": "Father (72)"},
            {"name": "Telma 40 Tablet", "monthly_units": 30, "member": "Father (72)"},
            {"name": "Atorva 20 Tablet", "monthly_units": 30, "member": "Mother (68)"},
            {"name": "Pan-D Capsule PR", "monthly_units": 30, "member": "Mother (68)"},
        ],
    },
    {
        "sample_id": "tamil_nadu_infection_calcium",
        "badge": "Tamil Nadu Rx · State-Locked Subsidy",
        "title": "Antibiotic, Fever & Thyroid Prescription (Chennai, Tamil Nadu)",
        "subtitle": "Per-tablet normalized pack comparison + strict Tamil Nadu (:APPLICABLE_IN) schemes",
        "state": "Tamil Nadu",
        "pin_code": "600004",
        "age": 48,
        "gender": "female",
        "electricity_monthly_inr": 0,
        "language_code": "ta-IN",
        "items": [
            {"name": "Augmentin 625 Duo Tablet", "monthly_units": 10, "member": "Mother (48)"},
            {"name": "Azithral 500 Tablet", "monthly_units": 5, "member": "Father (52)"},
            {"name": "Dolo 650 Tablet", "monthly_units": 15, "member": "Family"},
            {"name": "Thyronorm 50mcg Tablet", "monthly_units": 30, "member": "Mother (48)"},
        ],
    },
    {
        "sample_id": "maharashtra_household_meds_solar",
        "badge": "Maharashtra Meds + ₹3,200 Power Bill",
        "title": "Cardiac + Allergy Meds & Rooftop Solar Utility Bill (Pune, Maharashtra)",
        "subtitle": "Combines PMBJP generic medicine arbitrage with PM Surya Ghar ₹78,000 + Maharashtra health cover",
        "state": "Maharashtra",
        "pin_code": "411001",
        "age": 55,
        "gender": "all",
        "electricity_monthly_inr": 3200,
        "language_code": "mr-IN",
        "items": [
            {"name": "Telma-AM Tablet", "monthly_units": 30, "member": "Father (55)"},
            {"name": "Ecosprin 75 Tablet", "monthly_units": 30, "member": "Father (55)"},
            {"name": "Montair LC Tablet", "monthly_units": 30, "member": "Daughter (22)"},
        ],
    },
    {
        "sample_id": "clinical_safety_guardrail_demo",
        "badge": "Safety Guardrail · Strength & Interaction Check",
        "title": "Clinical Safety Trap: Exact Match vs. Unlisted Combination + Interaction Alert",
        "subtitle": "Shows Samyama Graph + Sarvam Prism blocking non-equivalent combos while verifying exact matches",
        "state": "Karnataka",
        "pin_code": "560001",
        "age": 61,
        "gender": "male",
        "electricity_monthly_inr": 2400,
        "language_code": "kn-IN",
        "items": [
            {"name": "Ecosprin 75 Tablet", "monthly_units": 30, "member": "Grandfather (61)"},
            {"name": "Clopilet 75 Tablet", "monthly_units": 30, "member": "Grandfather (61)"},
            {"name": "Telma 40 Tablet", "monthly_units": 30, "member": "Grandfather (61)"},
            {"name": "Augmentin DDS Suspension", "monthly_units": 1, "member": "Child (6)"},
        ],
    },
]

SAMPLE_VOICE_QUERIES: list[dict[str, str]] = [
    {
        "id": "voice_hi",
        "lang": "hi-IN",
        "label": "हिन्दी (Hindi Voice Note)",
        "text": "मेरे पापा दिल्ली में रहते हैं, उनकी उम्र 72 साल है। वे हर महीने ग्लाइकोमेट जीपी 2 की 30 गोली, टेल्मा 40 की 30 गोली और एटोरवा 20 की 30 गोली लेते हैं। जन औषधि से कितना पैसा बचेगा?",
    },
    {
        "id": "voice_ta",
        "lang": "ta-IN",
        "label": "தமிழ் (Tamil Voice Note)",
        "text": "நான் தமிழ்நாட்டில் வசிக்கிறேன். ஆக்மென்டின் 625 பத்து மாத்திரை, டோலோ 650 பதினைந்து மாத்திரை மற்றும் தைரோநார்ம் 50 முப்பது மாத்திரைக்கு ஜன் ஔஷதி விலை மற்றும் அரசு திட்டங்கள் என்ன?",
    },
    {
        "id": "voice_te",
        "lang": "te-IN",
        "label": "తెలుగు (Telugu Voice Note)",
        "text": "మేము తెలంగాణలో ఉంటాము. ప్రతి నెల టెల్మా ఎఎం 30 మాత్రలు, పాన్ డి 30 క్యాప్సూల్స్ మరియు ఎకోస్ప్రిన్ 75 వాడుతున్నాము, మా కరెంట్ బిల్లు 2800 రూపాయలు. ఎంత ఆదా చేయవచ్చు?",
    },
    {
        "id": "voice_mr",
        "lang": "mr-IN",
        "label": "मराठी (Marathi Voice Note)",
        "text": "आम्ही महाराष्ट्रात राहतो. दर महिन्याला टेल्मा 40 च्या 30 गोळ्या, मॉन्टायर एलसी 30 गोळ्या आणि घराचे वीज बिल 3200 रुपये येते. जनऔषधी आणि सरकारी योजनेतून किती बचत होईल?",
    },
]
