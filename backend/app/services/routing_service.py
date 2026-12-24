"""
Smart Query Understanding & Routing Service.

- Detects English vs Tamil script (Unicode range U+0B80..U+0BFF).
- Preserves the user's original query while extracting helpful category cues.
- Routes queries into one of the 7 college helpdesk categories:
  Examination, Attendance, Fees, Scholarship, Placement, Hostel, General enquiry.
"""

import re
from dataclasses import dataclass
from typing import Dict, List


TAMIL_CHAR_PATTERN = re.compile(r"[\u0B80-\u0BFF]")


CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "Examination": [
        # English
        "exam", "examination", "schedule", "timetable", "hall ticket", "admit card",
        "result", "revaluation", "photocopy", "arrear", "supplementary", "internal",
        "cia", "model exam", "practical", "lab exam", "theory", "pass mark", "passing",
        "coe", "controller of examination", "answer script", "grade", "cgpa", "gpa",
        "exam timing", "forenoon", "afternoon", "semester exam", "iat",
        # Tamil
        "தேர்வு", "பரீட்சை", "அட்டவணை", "ஹால் டிக்கெட்", "முடிவு", "மதிப்பெண்",
        "மறுமதிப்பீடு", "செய்முறை", "நேரம்", "அரியர்", "தேர்ச்சி",
    ],
    "Attendance": [
        # English
        "attendance", "condonation", "absent", "present", "shortage", "75%", "65%",
        "percentage", "medical certificate", "medical leave", "od", "on duty",
        "on-duty", "leave", "re-do", "redo", "lack of attendance", "detained",
        # Tamil
        "வருகை", "ஆஜர்", "சதவீதம்", "விடுப்பு", "மருத்துவ சான்றிதழ்", "குறைவு",
        "சலுகை", "ஓடி",
    ],
    "Fees": [
        # English
        "fee", "fees", "tuition", "payment", "pay", "deadline", "late fee", "fine",
        "receipt", "refund", "dd", "demand draft", "neft", "rtgs", "upi", "net banking",
        "caution deposit", "accounts", "dues", "installment", "extension", "cost",
        "amount", "how much", "structure",
        # Tamil
        "கட்டணம்", "பணம்", "செலுத்த", "கடைசி தேதி", "அபராதம்", "ரசீது",
        "திரும்ப", "வங்கி", "கணக்கு", "தொகை", "செமஸ்டர் கட்டணம்",
    ],
    "Scholarship": [
        # English
        "scholarship", "financial aid", "first graduate", "merit", "waiver",
        "post-matric", "post matric", "nsp", "ssp", "dbt", "income certificate",
        "community certificate", "bonafide", "bc", "mbc", "sc", "st", "stipend",
        "concession", "grant", "fee waiver",
        # Tamil
        "உதவித்தொகை", "கல்வி உதவி", "முதல் பட்டதாரி", "தகுதி", "தள்ளுபடி",
        "வருமான சான்றிதழ்", "சாதி சான்றிதழ்", "போனபைட்",
    ],
    "Placement": [
        # English
        "placement", "job", "campus drive", "recruiter", "company", "package", "lpa",
        "dream offer", "super dream", "resume", "interview", "aptitude", "internship",
        "noc", "tpc", "training", "eligibility", "tier-1", "dress code", "offer",
        "career", "coding", "salary", "ctc",
        # Tamil
        "வேலை", "வேலைவாய்ப்பு", "பயிற்சி", "நிறுவனம்", "நேர்காணல்", "சம்பளம்",
        "ரெஸ்யூம்", "இன்டர்ன்ஷிப்", "பிளேஸ்மென்ட்",
    ],
    "Hostel": [
        # English
        "hostel", "mess", "room", "warden", "outpass", "curfew", "gate", "timing",
        "wifi", "wi-fi", "laundry", "food", "breakfast", "lunch", "dinner",
        "kaveri", "vaigai", "yamuna", "cauvery", "ragging", "hostel fee", "rent",
        "sharing", "hot water", "roll call", "stay", "accommodation",
        # Tamil
        "விடுதி", "ஹாஸ்டல்", "உணவு", "மெஸ்", "அறை", "வார்டன்", "அவுட்பாஸ்",
        "நேரம்", "வாடகை", "தங்கும்", "நுழைவாயில்", "வெளியே",
    ],
    "General enquiry": [
        # English
        "college", "address", "location", "working hours", "library", "bus",
        "transport", "route", "holiday", "pongal", "circular", "contact", "phone",
        "email", "department", "ai&ds", "cse", "ece", "medical room", "ambulance",
        "helpline", "anti-ragging", "principal", "reception", "about", "calendar",
        "project", "phase",
        # Tamil
        "கல்லூரி", "முகவரி", "நூலகம்", "பேருந்து", "விடுமுறை", "பொங்கல்",
        "சுற்றறிக்கை", "தொடர்பு", "துறை", "நேரம்", "தொலைபேசி", "மின்னஞ்சல்",
    ],
}

# Lightweight Tamil -> English domain hint terms to boost BM25 matching when
# querying English college PDFs in Tamil. Original Tamil query is always preserved.
TAMIL_TO_ENGLISH_HINTS: Dict[str, str] = {
    "தேர்வு": "exam examination",
    "பரீட்சை": "exam examination",
    "அட்டவணை": "schedule timetable",
    "ஹால் டிக்கெட்": "hall ticket",
    "முடிவு": "result",
    "மறுமதிப்பீடு": "revaluation",
    "மதிப்பெண்": "marks pass criteria",
    "அரியர்": "arrear supplementary",
    "வருகை": "attendance",
    "சதவீதம்": "percentage minimum 75%",
    "மருத்துவ": "medical certificate condonation",
    "விடுப்பு": "leave od on-duty",
    "கட்டணம்": "fee fees tuition",
    "கடைசி தேதி": "deadline last date",
    "அபராதம்": "late fee fine penalty",
    "செலுத்த": "payment pay online upi",
    "ரசீது": "receipt",
    "உதவித்தொகை": "scholarship financial aid",
    "முதல் பட்டதாரி": "first graduate scholarship",
    "தள்ளுபடி": "waiver merit",
    "வேலைவாய்ப்பு": "placement campus drive",
    "வேலை": "placement job",
    "நேர்காணல்": "interview",
    "இன்டர்ன்ஷிப்": "internship noc",
    "விடுதி": "hostel room accommodation",
    "ஹாஸ்டல்": "hostel",
    "மெஸ்": "mess food timings",
    "உணவு": "mess food",
    "அவுட்பாஸ்": "outpass leave warden",
    "வார்டன்": "warden",
    "வாடகை": "rent hostel fee",
    "நூலகம்": "library",
    "பேருந்து": "bus transport route",
    "விடுமுறை": "holiday pongal",
    "பொங்கல்": "pongal holidays",
    "சுற்றறிக்கை": "circular",
    "தொடர்பு": "contact email phone",
    "முகவரி": "address location",
}


@dataclass
class QueryUnderstanding:
    original_query: str
    normalized_query: str
    search_query: str
    detected_language: str   # "en" or "ta"
    response_language: str   # "en" or "ta"
    category: str
    confidence: float
    matched_terms: List[str]


def detect_language(text: str) -> str:
    """Detect whether the text contains Tamil characters."""
    tamil_count = len(TAMIL_CHAR_PATTERN.findall(text))
    return "ta" if tamil_count >= 2 else "en"


def build_bilingual_search_query(query: str, detected_lang: str) -> str:
    """
    Preserve the original query and append domain hint keywords when Tamil
    terms match, improving hybrid BM25 + vector recall over English PDFs.
    """
    if detected_lang != "ta":
        return query

    hints: List[str] = []
    for ta_term, en_hint in TAMIL_TO_ENGLISH_HINTS.items():
        if ta_term in query:
            hints.append(en_hint)
    if not hints:
        return query
    return f"{query} {' '.join(hints)}"


def classify_query(query: str) -> tuple[str, float, List[str]]:
    """Classify a student query into a college helpdesk category."""
    q_lower = query.lower()
    scores: Dict[str, float] = {}
    matches: Dict[str, List[str]] = {}

    for category, keywords in CATEGORY_KEYWORDS.items():
        score = 0.0
        found: List[str] = []
        for kw in keywords:
            if kw in q_lower:
                # Longer phrases are more specific and receive higher weight
                weight = 2.0 if (" " in kw or len(kw) >= 10) else 1.0
                # Exact word boundary boost for short ASCII keywords
                if kw.isascii() and len(kw) <= 4:
                    if not re.search(rf"\b{re.escape(kw)}\b", q_lower):
                        continue
                score += weight
                found.append(kw)
        if score > 0:
            scores[category] = score
            matches[category] = found

    if not scores:
        return "General enquiry", 0.25, []

    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    best_cat, best_score = ranked[0]
    total_score = sum(scores.values())
    confidence = round(min(0.98, 0.35 + 0.63 * (best_score / max(total_score, 1.0))), 2)
    return best_cat, confidence, matches[best_cat]


def understand_query(query: str, language_pref: str = "auto") -> QueryUnderstanding:
    """Run full query understanding: language detection, normalization, routing."""
    cleaned = re.sub(r"\s+", " ", query).strip()
    detected_lang = detect_language(cleaned)
    response_lang = detected_lang if language_pref == "auto" else language_pref
    search_query = build_bilingual_search_query(cleaned, detected_lang)
    category, confidence, matched = classify_query(f"{cleaned} {search_query}")

    return QueryUnderstanding(
        original_query=cleaned,
        normalized_query=cleaned.lower(),
        search_query=search_query,
        detected_language=detected_lang,
        response_language=response_lang,
        category=category,
        confidence=confidence,
        matched_terms=matched,
    )
