import re

PATTERNS = {
    "registration_fee": r"\b(registration fee|training fee|deposit|pay money|processing fee|upfront)\b",
    "whatsapp_only": r"\b(whatsapp|telegram|signal)\s*(only|interview|hr|contact)?\b",
    "urgency": r"\b(urgent|immediately|apply within|limited seats|instant join|hurry)\b",
    "sensitive_id": r"\b(aadhaar|aadhar|pan card|bank details|otp|pin|cvv|passport copy)\b",
    "unrealistic_pay": r"\b(guaranteed income|earn \$\d+|no experience needed.*salary|work from home.*\$\d+)\b",
}

def detect_red_flags(text: str):
    text_l = text.lower()
    hits = [label for label, pat in PATTERNS.items() if re.search(pat, text_l)]
    score = min(len(hits) * 0.2, 1.0)
    return hits, score