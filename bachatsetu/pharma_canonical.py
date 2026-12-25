"""Deterministic pharmaceutical salt, dosage, form, release-profile, and pack-unit normalizer.

Shared identically between the Google Colab GPU knowledge-graph builder and the live
Samyama Graph + Sarvam Prism runtime so offline graph edges and live OCR/voice queries
produce 100% identical canonical composition keys (`0` parser drift).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Any

# Canonical salt base-name synonyms (after stripping common counter-ions that are dosed on base strength)
SALT_SYNONYMS: dict[str, str] = {
    "amoxicillin": "amoxycillin",
    "amoxycillin": "amoxycillin",
    "clavulanate": "clavulanic acid",
    "potassium clavulanate": "clavulanic acid",
    "clavulanic acid": "clavulanic acid",
    "diluted potassium clavulanate": "clavulanic acid",
    "acetaminophen": "paracetamol",
    "paracetamol": "paracetamol",
    "acetylsalicylic acid": "aspirin",
    "aspirin": "aspirin",
    "cholecalciferol": "vitamin d3",
    "colecalciferol": "vitamin d3",
    "vitamin d3": "vitamin d3",
    "mecobalamin": "methylcobalamin",
    "methylcobalamin": "methylcobalamin",
    "thyroxine": "levothyroxine",
    "l thyroxine": "levothyroxine",
    "levothyroxine": "levothyroxine",
    "salbutamol": "salbutamol",
    "albuterol": "salbutamol",
    "dicyclomine": "dicycloverine",
    "dicycloverine": "dicycloverine",
    "rabeprazole": "rabeprazole",
    "pantoprazole": "pantoprazole",
    "omeprazole": "omeprazole",
    "esomeprazole": "esomeprazole",
    "telmisartan": "telmisartan",
    "amlodipine": "amlodipine",
    "metformin": "metformin",
    "glimepiride": "glimepiride",
    "atorvastatin": "atorvastatin",
    "rosuvastatin": "rosuvastatin",
    "clopidogrel": "clopidogrel",
    "azithromycin": "azithromycin",
    "cefixime": "cefixime",
    "cefuroxime": "cefuroxime",
    "cefuroxime axetil": "cefuroxime",
    "cefpodoxime": "cefpodoxime",
    "cefpodoxime proxetil": "cefpodoxime",
    "levocetirizine": "levocetirizine",
    "cetirizine": "cetirizine",
    "montelukast": "montelukast",
    "fexofenadine": "fexofenadine",
    "domperidone": "domperidone",
    "ondansetron": "ondansetron",
    "aceclofenac": "aceclofenac",
    "diclofenac": "diclofenac",
    "ibuprofen": "ibuprofen",
    "etoricoxib": "etoricoxib",
    "pregabalin": "pregabalin",
    "gabapentin": "gabapentin",
    "vildagliptin": "vildagliptin",
    "sitagliptin": "sitagliptin",
    "teneligliptin": "teneligliptin",
    "dapagliflozin": "dapagliflozin",
    "empagliflozin": "empagliflozin",
    "voglibose": "voglibose",
    "losartan": "losartan",
    "olmesartan": "olmesartan",
    "olmesartan medoxomil": "olmesartan",
    "ramipril": "ramipril",
    "bisoprolol": "bisoprolol",
    "nebivolol": "nebivolol",
    "chlorthalidone": "chlorthalidone",
    "hydrochlorothiazide": "hydrochlorothiazide",
    "furosemide": "furosemide",
    "frusemide": "furosemide",
    "torsemide": "torsemide",
    "spironolactone": "spironolactone",
    "tamsulosin": "tamsulosin",
    "finasteride": "finasteride",
    "dutasteride": "dutasteride",
    "escitalopram": "escitalopram",
    "sertraline": "sertraline",
    "fluoxetine": "fluoxetine",
    "clonazepam": "clonazepam",
    "alprazolam": "alprazolam",
    "zolpidem": "zolpidem",
    "levetiracetam": "levetiracetam",
    "phenytoin": "phenytoin",
    "sodium valproate": "valproate",
    "valproic acid": "valproate",
    "calcium carbonate": "calcium",
    "elemental calcium": "calcium",
    "calcium": "calcium",
    "ferrous ascorbate": "ferrous ascorbate",
    "folic acid": "folic acid",
}

# Counter-ions / pharmacopoeial suffixes stripped after preserving distinct clinical salts (like metoprolol succinate vs tartrate)
PRESERVE_COMPOUND_SALTS: set[str] = {
    "metoprolol succinate",
    "metoprolol tartrate",
    "diclofenac potassium",
    "diclofenac sodium",
    "ferrous ascorbate",
    "ferrous sulphate",
    "ferrous fumarate",
    "calcium gluconate",
    "calcium citrate",
    "magnesium hydroxide",
    "aluminium hydroxide",
    "dried aluminium hydroxide",
    "sodium bicarbonate",
    "potassium chloride",
    "sodium chloride",
}

STRIP_TOKENS: set[str] = {
    "ip", "bp", "usp", "ph", "eur",
    "hydrochloride", "hcl", "dihydrate", "monohydrate", "trihydrate", "hemihydrate", "anhydrous",
    "sodium", "potassium", "calcium", "besilate", "besylate", "maleate", "fumarate",
    "citrate", "phosphate", "sulphate", "sulfate", "acetate", "nitrate", "bromide", "oxalate",
    "tartrate", "succinate", "mesylate", "tosylate", "axetil", "proxetil", "medoxomil", "cilexetil",
    "equivalent", "to", "eq", "as", "anhydrous", "base", "diluted",
    "sustained", "extended", "prolonged", "controlled", "modified", "delayed", "release",
    "gastro", "resistant", "enteric", "coated", "dispersible", "chewable", "effervescent",
    "film", "uncoated", "mouth", "dissolving", "orally", "disintegrating",
    "tablets", "tablet", "capsules", "capsule", "hard", "soft", "gelatin",
    "syrup", "suspension", "oral", "solution", "drops", "pediatric", "paediatric",
    "injection", "injectable", "cream", "ointment", "gel", "lotion", "powder", "sachet",
    "inhaler", "rotacaps", "rotacap", "respules", "respule", "nasal", "spray", "eye", "ear",
    "sr", "er", "xr", "cr", "pr", "mr", "dr", "ec", "dt", "md", "od",
}

MODIFIED_RELEASE_RE = re.compile(
    r"\b(?:sr|er|xr|cr|pr|mr|sustained[- ]release|extended[- ]release|prolonged[- ]release|controlled[- ]release|modified[- ]release)\b",
    re.IGNORECASE,
)

STRENGTH_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(mg|mcg|µg|ug|g|gm|iu|ml|million\s+spores|billion\s+spores|meq|%\s*w/[wv]|%)(?:\s*/\s*(\d+(?:\.\d+)?)?\s*(ml|g|actuation|dose))?",
    re.IGNORECASE,
)

SLASH_DUAL_STRENGTH_RE = re.compile(
    r"\(?\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)(?:\s*/\s*(\d+(?:\.\d+)?))?\s*(mg|mcg|µg|ug|g|gm|iu)\s*\)?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SaltComponent:
    salt: str
    amount: float
    unit: str
    per_unit: str = ""

    def key(self) -> str:
        amt = f"{int(self.amount)}" if abs(self.amount - round(self.amount)) < 1e-6 else f"{self.amount:.3f}".rstrip("0").rstrip(".")
        if self.per_unit:
            return f"{self.salt}:{amt}{self.unit}/{self.per_unit}"
        return f"{self.salt}:{amt}{self.unit}"


@dataclass
class ParsedFormulation:
    form_family: str  # ORAL_SOLID, ORAL_LIQUID, INHALATION, TOPICAL, OPHTHALMIC_OTIC_NASAL, INJECTABLE, POWDER_SACHET, OTHER
    unit_kind: str    # tablet, ml, unit, gm, dose
    pack_units: float
    modified_release: bool
    components: list[SaltComponent]
    composition_key: str        # strict salt + strength + form_family key
    strict_release_key: str     # composition_key + release profile

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["components"] = [asdict(c) for c in self.components]
        return d


def detect_form_family(text: str) -> tuple[str, str]:
    """Return `(form_family, normalized_unit_kind)`."""
    t = text.lower()
    if any(k in t for k in ("inhaler", "rotacap", "respule", "octacap", "transcap", "nebuliser", "nebulizer", "mdi", "dpi")):
        return "INHALATION", "dose"
    if any(k in t for k in ("eye drop", "ear drop", "nasal spray", "nasal drop", "ophthalmic", "eye/ear", "eye ointment")):
        return "OPHTHALMIC_OTIC_NASAL", "ml"
    if any(k in t for k in ("injection", "vial", "ampoule", "prefilled syringe", "pfs", "infusion", "cartridge", "iv fluid")):
        return "INJECTABLE", "unit"
    if any(k in t for k in ("cream", "ointment", "gel", "lotion", "shampoo", "dusting powder", "liniment", "soap", "mouthwash", "gargle", "toothpaste")):
        return "TOPICAL", "gm"
    if any(k in t for k in ("syrup", "suspension", "oral solution", "drops", "elixir", "linctus", "liquid", "emulsion")):
        return "ORAL_LIQUID", "ml"
    if any(k in t for k in ("sachet", "granules", "ors", "oral powder")):
        return "POWDER_SACHET", "unit"
    if any(k in t for k in ("tablet", "capsule", "caplet", "pill", "lozenge", "tab", "cap")):
        return "ORAL_SOLID", "tablet"
    return "OTHER", "unit"


def parse_pack_units(pack_text: str, form_family: str) -> float:
    """Extract numeric count of tablets/capsules/ml/gm in a pack so prices normalize per single unit."""
    t = (pack_text or "").lower().strip()
    if not t:
        return 10.0 if form_family == "ORAL_SOLID" else 1.0
    # e.g. "10's", "15's", "strip of 10 tablets", "bottle of 100 ml syrup", "tube of 30 gm cream", "1x10"
    m_apostrophe = re.search(r"(\d+(?:\.\d+)?)\s*'\s*s\b", t)
    if m_apostrophe:
        return max(1.0, float(m_apostrophe.group(1)))
    m_mult = re.search(r"(\d+)\s*[x×]\s*(\d+(?:\.\d+)?)", t)
    if m_mult:
        return max(1.0, float(m_mult.group(1)) * float(m_mult.group(2)))
    m_of = re.search(r"(?:of|pack\s+of)?\s*(\d+(?:\.\d+)?)\s*(?:tablet|capsule|caplet|tab|cap|ml|gm|g\b|sachet|respule|rotacap|vial|ampoule|unit|strip|md|dose)", t)
    if m_of:
        return max(1.0, float(m_of.group(1)))
    m_num = re.search(r"(\d+(?:\.\d+)?)", t)
    if m_num:
        val = float(m_num.group(1))
        if val > 0:
            return val
    return 10.0 if form_family == "ORAL_SOLID" else 1.0


def _normalize_unit(val: float, raw_unit: str) -> tuple[float, str]:
    u = raw_unit.lower().replace(" ", "")
    if u in ("mcg", "µg", "ug"):
        # convert 1000 mcg -> 1 mg for consistent comparison, keep mcg below 1000
        if val >= 1000 and abs(val % 1000) < 1e-6:
            return val / 1000.0, "mg"
        return val, "mcg"
    if u in ("g", "gm"):
        if val < 10:
            return val * 1000.0, "mg"
        return val, "g"
    if u.startswith("%"):
        return val, "%"
    if "million" in u:
        return val, "Mspores"
    if "billion" in u:
        return val, "Bspores"
    if u == "meq":
        return val, "meq"
    if u == "iu":
        return val, "iu"
    if u == "ml":
        return val, "ml"
    return val, "mg"


def normalize_salt_name(raw_name: str) -> str:
    s = raw_name.lower()
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"[^a-z0-9\s+]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    if not s:
        return ""
    for comp in PRESERVE_COMPOUND_SALTS:
        if comp in s:
            return SALT_SYNONYMS.get(comp, comp)
    # Check multi-word synonyms before stripping tokens
    for k, v in SALT_SYNONYMS.items():
        if " " in k and k in s:
            return v
    tokens = [tok for tok in s.split() if tok not in STRIP_TOKENS and not tok.isdigit()]
    cleaned = " ".join(tokens).strip()
    if not cleaned:
        return ""
    return SALT_SYNONYMS.get(cleaned, cleaned)


def parse_salt_components(raw_composition: str) -> list[SaltComponent]:
    """Parse both branded ('Amoxycillin (500mg) + Clavulanic Acid (125mg)') and
    PMBJP ('Amoxycillin 500mg and Potassium Clavulanate 125mg Tablets IP' or
    'Aceclofenac Tablets IP 100 mg' or 'Amoxicillin and Potassium Clavulanate Tablets IP 625 mg') strings.
    """
    txt = (raw_composition or "").strip()
    if not txt:
        return []

    # Normalize separators: '+', ' and ', ' & ', ',', ' with '
    # Careful with commas inside thousands like '1,000 mg' or '60,000 IU'
    txt_clean = re.sub(r"(\d),(\d{3})", r"\1\2", txt)
    # Expand shorthand dual/triple strengths like "Benidipine + Telmisartan Tablet (4/40 Mg)" -> "4 mg ; 40 mg"
    # Keep them in the same part (no "/" separator) so the multi-match branch pairs pending_salts + current salt 1:1!
    def _expand_slash_strengths(m: re.Match[str]) -> str:
        u = m.group(4)
        nums = [m.group(1), m.group(2)] + ([m.group(3)] if m.group(3) else [])
        return " " + " ".join(f"{n}{u}" for n in nums) + " "

    txt_clean = SLASH_DUAL_STRENGTH_RE.sub(_expand_slash_strengths, txt_clean)

    parts = re.split(
        r"\s*(?:\+|\band\b|&|\bwith\b|,)\s*|\s+/\s+(?![0-9]*\s*(?:ml|g|actuation|dose)\b)",
        txt_clean,
        flags=re.IGNORECASE,
    )

    components: list[SaltComponent] = []
    pending_salts: list[str] = []

    for part in parts:
        p = part.strip()
        if not p:
            continue
        matches = list(STRENGTH_RE.finditer(p))
        if len(matches) == 1:
            m = matches[0]
            raw_val = float(m.group(1))
            val, unit = _normalize_unit(raw_val, m.group(2))
            per_u = ""
            if m.group(4):
                per_n = m.group(3) or "1"
                per_u = f"{per_n}{m.group(4).lower()}"
            # Remove the matched strength substring before normalizing salt name
            salt_raw = (p[:m.start()] + " " + p[m.end():]).strip()
            salt = normalize_salt_name(salt_raw)
            if salt:
                if pending_salts:
                    # Special case: "Amoxicillin and Potassium Clavulanate Tablets IP 625 mg" (500 + 125 standard co-amoxiclav)
                    if len(pending_salts) == 1 and {pending_salts[0], salt} == {"amoxycillin", "clavulanic acid"} and unit == "mg":
                        if abs(val - 625) < 1e-6:
                            components.append(SaltComponent("amoxycillin", 500.0, "mg"))
                            components.append(SaltComponent("clavulanic acid", 125.0, "mg"))
                            pending_salts.clear()
                            continue
                        if abs(val - 375) < 1e-6:
                            components.append(SaltComponent("amoxycillin", 250.0, "mg"))
                            components.append(SaltComponent("clavulanic acid", 125.0, "mg"))
                            pending_salts.clear()
                            continue
                        if abs(val - 1000) < 1e-6:
                            components.append(SaltComponent("amoxycillin", 875.0, "mg"))
                            components.append(SaltComponent("clavulanic acid", 125.0, "mg"))
                            pending_salts.clear()
                            continue
                    pending_salts.clear()
                components.append(SaltComponent(salt=salt, amount=val, unit=unit, per_unit=per_u))
        elif len(matches) > 1:
            # Multiple strengths in a single unsplit clause (e.g. "Telmisartan 40mg Amlodipine 5mg" or "80mg/480mg")
            if pending_salts and len(matches) == len(pending_salts) + 1:
                # e.g. "Artemether and Lumefantrine Tablets 80 mg/480 mg"
                first_salt_chunk = p[:matches[0].start()]
                last_salt = normalize_salt_name(first_salt_chunk)
                all_salts = pending_salts + ([last_salt] if last_salt else [])
                pending_salts.clear()
                if len(all_salts) == len(matches):
                    for s_name, m in zip(all_salts, matches):
                        val, unit = _normalize_unit(float(m.group(1)), m.group(2))
                        components.append(SaltComponent(salt=s_name, amount=val, unit=unit))
                    continue
            prev_end = 0
            for m in matches:
                salt_chunk = p[prev_end:m.start()]
                salt = normalize_salt_name(salt_chunk)
                val, unit = _normalize_unit(float(m.group(1)), m.group(2))
                per_u = f"{m.group(3) or '1'}{m.group(4).lower()}" if m.group(4) else ""
                if salt:
                    components.append(SaltComponent(salt=salt, amount=val, unit=unit, per_unit=per_u))
                prev_end = m.end()
        else:
            salt = normalize_salt_name(p)
            if salt:
                pending_salts.append(salt)

    # Any trailing unmatched salt (e.g. unquantified probiotic/excipient active) must be preserved
    # so a 3-ingredient formulation never masquerades as a 2-ingredient formulation!
    for leftover in pending_salts:
        components.append(SaltComponent(salt=leftover, amount=0.0, unit="present"))

    # Deduplicate and sort components deterministically by salt name
    by_salt: dict[str, SaltComponent] = {}
    for c in components:
        by_salt[c.key()] = c
    return sorted(by_salt.values(), key=lambda x: (x.salt, x.amount, x.unit))


def parse_medicine_record(
    name_or_generic: str,
    salt_composition: str = "",
    pack_label: str = "",
) -> ParsedFormulation:
    full_context = f"{name_or_generic} {salt_composition} {pack_label}".strip()
    form_family, unit_kind = detect_form_family(full_context)
    pack_units = parse_pack_units(pack_label, form_family)
    mod_rel = bool(MODIFIED_RELEASE_RE.search(full_context))
    comps = parse_salt_components(salt_composition if salt_composition.strip() else name_or_generic)

    comp_part = "+".join(c.key() for c in comps) if comps else "UNPARSED"
    comp_key = f"{form_family}|{comp_part}" if comps else ""
    rel_tag = "MR" if mod_rel else "IR"
    strict_key = f"{comp_key}|{rel_tag}" if comp_key else ""
    return ParsedFormulation(
        form_family=form_family,
        unit_kind=unit_kind,
        pack_units=pack_units,
        modified_release=mod_rel,
        components=comps,
        composition_key=comp_key,
        strict_release_key=strict_key,
    )
