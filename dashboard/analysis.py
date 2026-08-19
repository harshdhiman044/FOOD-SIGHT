"""
analysis.py — Rule-based PDF text extraction and violation detection.

Design notes:
- Uses `pypdf` for text extraction (no external API needed).
- Keyword rules map phrases to violation descriptions and severity.
- Structured so an AI/NLP backend can replace this later with minimal changes
  — just swap out `analyze_text()` to return the same list format.
"""

import re

try:
    from pypdf import PdfReader
    PYPDF_AVAILABLE = True
except ImportError:
    PYPDF_AVAILABLE = False


# ── Keyword Rules ────────────────────────────────────────────────────────────
# Each rule: (regex_pattern, human-readable description, severity)
VIOLATION_RULES = [
    # CRITICAL
    (r'pest|rodent|cockroach|rat|mice|infestation|vermin',
     'Evidence of pest or rodent activity observed', 'Critical'),
    (r'contaminat|cross.?contaminat',
     'Cross-contamination risk identified', 'Critical'),
    (r'sewage|wastewater overflow|sewage leak',
     'Sewage or wastewater overflow detected', 'Critical'),
    (r'mold|mould|fungal growth',
     'Mold or fungal growth found on food contact surfaces', 'Critical'),
    (r'food.?poison|illness.?report|gastro|salmonell|e.?coli',
     'Food-borne illness complaints linked to this establishment', 'Critical'),

    # MAJOR
    (r'expired|out.?of.?date|past.?use.?by|stale food|past best.?before',
     'Expired or out-of-date food products found', 'Major'),
    (r'temperature|cold.?chain|hot.?hold|improper.?storage.?temp|refrigerat',
     'Temperature control violations detected', 'Major'),
    (r'hygiene|handwash|glove|personal.?hygiene|staff.?hygiene',
     'Inadequate personal hygiene practices observed', 'Major'),
    (r'raw.?meat|cooked.?food.?separation|raw.?poultry',
     'Raw and cooked food not properly separated', 'Major'),
    (r'no.?permit|operating.?without.?license|unlicensed',
     'Operating without required permits or licenses', 'Major'),

    # MINOR
    (r'missing.?documen|incomplete.?record|record.?keeping',
     'Incomplete or missing food safety documentation', 'Minor'),
    (r'improper.?label|unlabeled.?container|mislabel',
     'Improper or missing labeling on food containers', 'Minor'),
    (r'improper.?storage|poor.?storage|storage.?condition',
     'Improper food storage conditions observed', 'Minor'),
    (r'dirty|unclean|grimy|floor.?dirty|surface.?dirty',
     'Unclean surfaces or floors observed', 'Minor'),
    (r'no.?soap|hand.?sanitizer.?empty|soap.?dispenser',
     'Handwashing station not properly stocked', 'Minor'),
    (r'pest.?trap|bait.?station|pest.?control.?log',
     'Pest control documentation incomplete', 'Minor'),
    (r'cracked|broken.?equipment|damaged.?surface',
     'Damaged equipment or surfaces that may harbor bacteria', 'Minor'),
]


def extract_text_from_pdf(pdf_file) -> str:
    """Extract all text from an uploaded PDF file object."""
    if not PYPDF_AVAILABLE:
        return ""
    try:
        reader = PdfReader(pdf_file)
        pages_text = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                pages_text.append(text)
        return "\n".join(pages_text)
    except Exception:
        return ""


def analyze_text(text: str) -> list[dict]:
    """
    Run keyword rules against extracted text.
    Returns a list of unique violations: [{'description': ..., 'severity': ...}]
    Deduplicates by description so the same rule doesn't fire multiple times.
    """
    if not text:
        return []

    text_lower = text.lower()
    found = []
    seen_descriptions = set()

    for pattern, description, severity in VIOLATION_RULES:
        if re.search(pattern, text_lower):
            if description not in seen_descriptions:
                found.append({'description': description, 'severity': severity})
                seen_descriptions.add(description)

    return found


def compute_inspection_risk(violations: list[dict]) -> int:
    """
    Convert violation list into a 0–100 inspection risk score.
    Critical = 30 pts each (cap at 60)
    Major    = 15 pts each (cap at 45)
    Minor    =  5 pts each (cap at 20)
    Total capped at 100.
    """
    critical = sum(1 for v in violations if v['severity'] == 'Critical')
    major    = sum(1 for v in violations if v['severity'] == 'Major')
    minor    = sum(1 for v in violations if v['severity'] == 'Minor')

    score = min(60, critical * 30) + min(45, major * 15) + min(20, minor * 5)
    return min(100, score)


def analyze_review_complaints(content: str) -> list[str]:
    """
    Detect complaint categories from a single review text.
    Returns a list of category names.
    """
    REVIEW_RULES = [
        (r'dirty|filthy|unclean|disgust|unhygienic|grimy', 'Hygiene'),
        (r'pest|cockroach|rat|fly|insect|bug|rodent|ant', 'Pests'),
        (r'sick|ill|vomit|food.?poison|stomach|nausea|diarrhea', 'Food Poisoning'),
        (r'stale|expired|old food|rotten|bad smell|off food', 'Stale/Expired Food'),
        (r'contaminat|foreign.?object|hair in|found in food', 'Contamination'),
        (r'cold food|lukewarm|not hot|improper temp', 'Temperature Issues'),
        (r'rude|unprofessional|aggressive|poor service', 'Poor Service'),
    ]
    text_lower = content.lower()
    categories = []
    for pattern, label in REVIEW_RULES:
        if re.search(pattern, text_lower):
            categories.append(label)
    return categories
