"""ICD-10 lookup for conditions commonly recorded in East African facilities.

Ships a curated, offline subset (not the full WHO classification) covering
the diagnoses that dominate outpatient registers, plus format validation and
chapter resolution for any well-formed code. No network, no dependencies.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_CODE_RE = re.compile(r"^[A-Z]\d{2}(\.\d{1,4})?$")

# Curated subset: code -> title. Titles follow WHO ICD-10 short titles.
_CODES: dict[str, str] = {
    "A00": "Cholera", "A01": "Typhoid and paratyphoid fevers",
    "A03": "Shigellosis", "A06": "Amoebiasis", "A09": "Infectious gastroenteritis and colitis",
    "A15": "Respiratory tuberculosis", "A16": "Respiratory tuberculosis, not confirmed",
    "A18": "Tuberculosis of other organs", "A27": "Leptospirosis",
    "A35": "Other tetanus", "A36": "Diphtheria", "A37": "Whooping cough",
    "A39": "Meningococcal infection", "A41": "Other sepsis",
    "A53": "Other and unspecified syphilis", "A54": "Gonococcal infection",
    "A59": "Trichomoniasis", "A63": "Other predominantly sexually transmitted diseases",
    "B05": "Measles", "B06": "Rubella", "B15": "Acute hepatitis A",
    "B16": "Acute hepatitis B", "B17": "Other acute viral hepatitis",
    "B18": "Chronic viral hepatitis", "B20": "HIV disease",
    "B24": "Unspecified HIV disease", "B26": "Mumps", "B27": "Infectious mononucleosis",
    "B34": "Viral infection of unspecified site", "B35": "Dermatophytosis",
    "B50": "Plasmodium falciparum malaria", "B51": "Plasmodium vivax malaria",
    "B52": "Plasmodium malariae malaria", "B53": "Other parasitologically confirmed malaria",
    "B54": "Unspecified malaria", "B65": "Schistosomiasis",
    "B76": "Hookworm diseases", "B77": "Ascariasis", "B80": "Enterobiasis",
    "B86": "Scabies", "B99": "Other and unspecified infectious diseases",
    "C50": "Malignant neoplasm of breast", "C53": "Malignant neoplasm of cervix uteri",
    "C61": "Malignant neoplasm of prostate",
    "D50": "Iron deficiency anaemia", "D57": "Sickle-cell disorders",
    "D64": "Other anaemias",
    "E10": "Type 1 diabetes mellitus", "E11": "Type 2 diabetes mellitus",
    "E14": "Unspecified diabetes mellitus", "E40": "Kwashiorkor",
    "E41": "Nutritional marasmus", "E43": "Unspecified severe protein-energy malnutrition",
    "E44": "Protein-energy malnutrition of moderate and mild degree",
    "E46": "Unspecified protein-energy malnutrition", "E66": "Obesity",
    "F10": "Mental and behavioural disorders due to use of alcohol",
    "F20": "Schizophrenia", "F32": "Depressive episode", "F41": "Other anxiety disorders",
    "G40": "Epilepsy", "G43": "Migraine", "G44": "Other headache syndromes",
    "H10": "Conjunctivitis", "H52": "Disorders of refraction and accommodation",
    "H66": "Suppurative and unspecified otitis media",
    "I10": "Essential (primary) hypertension", "I11": "Hypertensive heart disease",
    "I20": "Angina pectoris", "I21": "Acute myocardial infarction",
    "I50": "Heart failure", "I63": "Cerebral infarction", "I64": "Stroke, not specified",
    "J00": "Acute nasopharyngitis (common cold)", "J01": "Acute sinusitis",
    "J02": "Acute pharyngitis", "J03": "Acute tonsillitis",
    "J04": "Acute laryngitis and tracheitis", "J06": "Acute upper respiratory infection",
    "J11": "Influenza, virus not identified", "J12": "Viral pneumonia",
    "J15": "Bacterial pneumonia", "J18": "Pneumonia, unspecified organism",
    "J20": "Acute bronchitis", "J21": "Acute bronchiolitis",
    "J30": "Vasomotor and allergic rhinitis", "J44": "Other chronic obstructive pulmonary disease",
    "J45": "Asthma",
    "K02": "Dental caries", "K04": "Diseases of pulp and periapical tissues",
    "K21": "Gastro-oesophageal reflux disease", "K25": "Gastric ulcer",
    "K27": "Peptic ulcer, site unspecified", "K29": "Gastritis and duodenitis",
    "K35": "Acute appendicitis", "K40": "Inguinal hernia",
    "K59": "Other functional intestinal disorders", "K70": "Alcoholic liver disease",
    "L01": "Impetigo", "L02": "Cutaneous abscess, furuncle and carbuncle",
    "L03": "Cellulitis", "L20": "Atopic dermatitis", "L30": "Other dermatitis",
    "L50": "Urticaria",
    "M05": "Rheumatoid arthritis", "M10": "Gout", "M15": "Polyarthrosis",
    "M54": "Dorsalgia (back pain)", "M79": "Other soft tissue disorders",
    "N10": "Acute tubulo-interstitial nephritis", "N18": "Chronic kidney disease",
    "N30": "Cystitis", "N39": "Other disorders of urinary system",
    "N40": "Hyperplasia of prostate", "N70": "Salpingitis and oophoritis",
    "N73": "Other female pelvic inflammatory diseases",
    "N76": "Other inflammation of vagina and vulva",
    "O00": "Ectopic pregnancy", "O03": "Spontaneous abortion",
    "O10": "Pre-existing hypertension complicating pregnancy",
    "O14": "Gestational hypertension with significant proteinuria (pre-eclampsia)",
    "O20": "Haemorrhage in early pregnancy", "O21": "Excessive vomiting in pregnancy",
    "O26": "Maternal care for other conditions related to pregnancy",
    "O30": "Multiple gestation", "O32": "Maternal care for malpresentation of fetus",
    "O42": "Premature rupture of membranes", "O63": "Long labour",
    "O72": "Postpartum haemorrhage", "O80": "Single spontaneous delivery",
    "O82": "Single delivery by caesarean section", "O99": "Other maternal diseases",
    "P07": "Disorders related to short gestation and low birth weight",
    "P36": "Bacterial sepsis of newborn",
    "R05": "Cough", "R10": "Abdominal and pelvic pain", "R11": "Nausea and vomiting",
    "R19": "Other symptoms involving the digestive system",
    "R50": "Fever of other and unknown origin", "R51": "Headache",
    "R53": "Malaise and fatigue",
    "S06": "Intracranial injury", "S42": "Fracture of shoulder and upper arm",
    "S52": "Fracture of forearm", "S72": "Fracture of femur",
    "S82": "Fracture of lower leg, including ankle", "T14": "Injury of unspecified body region",
    "T30": "Burn and corrosion, body region unspecified",
    "Z00": "General examination without complaint", "Z23": "Encounter for immunization",
    "Z30": "Encounter for contraceptive management",
    "Z34": "Encounter for supervision of normal pregnancy",
    "Z39": "Encounter for postpartum care and examination",
    "Z71": "Persons encountering health services for counselling",
}

_CHAPTERS: list[tuple[str, str, str]] = [
    ("A00", "B99", "I — Certain infectious and parasitic diseases"),
    ("C00", "D49", "II — Neoplasms"),
    ("D50", "D89", "III — Diseases of the blood and immune mechanism"),
    ("E00", "E89", "IV — Endocrine, nutritional and metabolic diseases"),
    ("F00", "F99", "V — Mental and behavioural disorders"),
    ("G00", "G99", "VI — Diseases of the nervous system"),
    ("H00", "H59", "VII — Diseases of the eye and adnexa"),
    ("H60", "H95", "VIII — Diseases of the ear and mastoid process"),
    ("I00", "I99", "IX — Diseases of the circulatory system"),
    ("J00", "J99", "X — Diseases of the respiratory system"),
    ("K00", "K95", "XI — Diseases of the digestive system"),
    ("L00", "L99", "XII — Diseases of the skin and subcutaneous tissue"),
    ("M00", "M99", "XIII — Diseases of the musculoskeletal system"),
    ("N00", "N99", "XIV — Diseases of the genitourinary system"),
    ("O00", "O9A", "XV — Pregnancy, childbirth and the puerperium"),
    ("P00", "P96", "XVI — Conditions originating in the perinatal period"),
    ("Q00", "Q99", "XVII — Congenital malformations"),
    ("R00", "R99", "XVIII — Symptoms and abnormal findings"),
    ("S00", "T88", "XIX — Injury, poisoning and external causes"),
    ("V00", "Y99", "XX — External causes of morbidity and mortality"),
    ("Z00", "Z99", "XXI — Factors influencing health status"),
    ("U00", "U99", "XXII — Codes for special purposes"),
]


@dataclass(frozen=True)
class IcdEntry:
    code: str
    title: str
    chapter: str


def normalize_code(code: str) -> str:
    """Upper-case, strip spaces; insert the dot in e.g. ``B509`` -> ``B50.9``."""
    c = (code or "").strip().upper().replace(" ", "")
    if re.fullmatch(r"[A-Z]\d{3,}", c):
        c = c[:3] + "." + c[3:]
    return c


def is_valid_format(code: str) -> bool:
    return bool(_CODE_RE.match(normalize_code(code)))


def chapter_for(code: str) -> str | None:
    base = normalize_code(code)[:3]
    if not is_valid_format(code):
        return None
    for lo, hi, name in _CHAPTERS:
        if lo <= base <= hi:
            return name
    return None


def lookup(code: str) -> IcdEntry | None:
    """Look up a code in the bundled subset (falls back to its 3-char block)."""
    c = normalize_code(code)
    title = _CODES.get(c) or _CODES.get(c[:3])
    if title is None:
        return None
    return IcdEntry(code=c, title=title, chapter=chapter_for(c) or "")


def search(term: str, limit: int = 20) -> list[IcdEntry]:
    """Case-insensitive substring search over titles and codes."""
    t = term.strip().lower()
    if not t:
        return []
    out = [
        IcdEntry(code=c, title=title, chapter=chapter_for(c) or "")
        for c, title in sorted(_CODES.items())
        if t in title.lower() or t in c.lower()
    ]
    return out[:limit]


def all_codes() -> dict[str, str]:
    return dict(_CODES)
