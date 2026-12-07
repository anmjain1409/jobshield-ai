"""Transparent rule-based warning signs shown next to the ML prediction.

These rules do not change the model's decision; they point the user at concrete,
well-known scam indicators in the text so the result can be sanity-checked.
"""
import re

_RULES = [
    ("fee", "high", "Asks for money (registration, training, processing or security fee/deposit).",
     r"\b(registration|processing|training|security|application|joining|refundable)\s+(fee|deposit|charge)s?\b"
     r"|\b(pay|send|transfer)\b[^.]{0,40}\b(fee|deposit|money|amount)\b|\bwire transfer\b|\bgift cards?\b"),
    ("messaging", "high", "Moves the conversation to WhatsApp / Telegram / text messages.",
     r"\b(whatsapp|telegram|signal app)\b"),
    ("free_email", "medium", "Contact is a free e-mail address (gmail, yahoo, outlook, hotmail) instead of a company domain.",
     r"@(gmail|yahoo|outlook|hotmail|rediffmail|aol)\.[a-z.]+"),
    ("easy_money", "medium", "Promises unusually easy or high income.",
     r"\b(earn|make)\s+(up to\s+)?[$₹£€]?\s?\d[\d,]*\s*(/|per)\s*(day|week|hour)\b|\beasy money\b"
     r"|\bguaranteed (income|salary|job|profit)\b|\bget rich\b"),
    ("no_experience", "low", "Claims no experience / interview / qualification is needed.",
     r"\bno (experience|interview|qualification|skills?)\s+(is\s+)?(needed|required|necessary)\b"
     r"|\bwithout (any )?(experience|interview)\b|\bno interview\b"),
    ("urgency", "low", "Uses urgency or pressure language.",
     r"\b(urgent(ly)?|immediate(ly)? (joining|start|hiring)|apply now|limited (seats|slots|positions)|hurry)\b"),
    ("personal_data", "high", "Asks for sensitive personal data (bank account, SSN, ID/passport copy, OTP).",
     r"\b(bank account|account number|ssn|social security|passport (copy|scan)|aadhaar|aadhar|credit card|otp|password)\b"),
]
_COMPILED = [(k, sev, msg, re.compile(p, re.IGNORECASE)) for k, sev, msg, p in _RULES]


def find_red_flags(job: dict, prediction: dict = None) -> list:
    """Return a list of {'severity', 'message'} dicts."""
    text = " ".join(str(job.get(f, "")) for f in
                    ("title", "company", "company_profile", "description", "requirements", "benefits"))
    flags = []
    for code, sev, msg, rx in _COMPILED:
        m = rx.search(text)
        if m:   # `evidence` is the exact phrase found in the submitted text
            flags.append({"code": code, "severity": sev, "message": msg,
                          "evidence": " ".join(m.group(0).split())[:80]})

    if not str(job.get("company_profile", "")).strip():
        flags.append({"code": "no_profile", "severity": "low",
                      "message": "No company profile was provided, so the employer cannot be assessed."})
    if not str(job.get("company", "")).strip():
        flags.append({"code": "no_company", "severity": "low", "message": "No company name was provided."})
    if len(str(job.get("description", "")).split()) < 30:
        flags.append({"code": "short", "severity": "low",
                      "message": "The job description is very short; predictions on short texts are less reliable."})
    if prediction is not None and 0 < prediction.get("confidence", 1) < 0.6:
        flags.append({"code": "low_confidence", "severity": "low",
                      "message": "The model is not very confident about this result."})
    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(flags, key=lambda f: order[f["severity"]])
