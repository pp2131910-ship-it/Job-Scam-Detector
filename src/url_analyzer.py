import re
from urllib.parse import urlparse

URL_PATTERN = re.compile(r"https?://[^\s<>'\"]+|www\.[^\s<>'\"]+", re.IGNORECASE)

SHORTENER_DOMAINS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "rb.gy",
    "cutt.ly",
}

FORM_DOMAINS = {
    "forms.gle",
    "docs.google.com",
    "typeform.com",
}

TRUSTED_SUFFIXES = (
    ".ac.in",
    ".edu.in",
    ".edu",
    ".gov.in",
)

TYPOSQUAT_TARGETS = {
    "google": "g00gle",
    "amazon": "amaz0n",
    "microsoft": "micros0ft",
    "linkedin": "linkedln",
}


def extract_urls(text: str) -> list[str]:
    if not text:
        return []
    urls = URL_PATTERN.findall(text)
    cleaned = []
    for url in urls:
        u = url.rstrip(".,);]}>")
        if u.lower().startswith("www."):
            u = "https://" + u
        cleaned.append(u)
    return list(dict.fromkeys(cleaned))


def analyze_url(url: str) -> dict:
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]

    is_shortener = host in SHORTENER_DOMAINS
    is_form = host in FORM_DOMAINS or "forms" in parsed.path.lower()
    is_trusted = any(host.endswith(suffix) for suffix in TRUSTED_SUFFIXES)

    typosquat_hits = [
        brand for brand, fake in TYPOSQUAT_TARGETS.items() if fake in host or (brand in host and not host.endswith(f"{brand}.com"))
    ]

    risk_delta = 0.0
    reasons = []

    if is_shortener:
        risk_delta += 0.20
        reasons.append(f"shortener:{host}")
    if is_form and not is_trusted:
        risk_delta += 0.10
        reasons.append(f"external_form:{host}")
    if typosquat_hits:
        risk_delta += 0.35
        reasons.append(f"lookalike_domain:{','.join(typosquat_hits)}")
    if is_trusted:
        risk_delta -= 0.15
        reasons.append(f"trusted_domain:{host}")

    return {
        "url": url,
        "host": host,
        "is_shortener": is_shortener,
        "is_form": is_form,
        "is_trusted": is_trusted,
        "typosquat_hits": typosquat_hits,
        "risk_delta": round(risk_delta, 3),
        "reasons": reasons,
    }


def analyze_text_urls(text: str) -> list[dict]:
    return [analyze_url(u) for u in extract_urls(text)]
