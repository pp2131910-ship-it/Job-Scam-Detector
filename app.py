import os
import re
import sys
import joblib
import streamlit as st

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(REPO_ROOT, "src")
for path in (REPO_ROOT, SRC_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    from src.url_analyzer import analyze_text_urls
except ImportError:
    analyze_text_urls = None

st.set_page_config(page_title="Job Scam Detector", page_icon="🛡️", layout="centered")

st.markdown("""
<style>
    .hero-card {
        background: linear-gradient(135deg, #2563EB 0%, #0EA5E9 55%, #10B981 100%);
        padding: 22px 26px;
        border-radius: 16px;
        color: #FFFFFF;
        margin: 8px 0 18px 0;
        box-shadow: 0 10px 24px rgba(37, 99, 235, 0.16);
    }
    .hero-card h1 {
        margin: 0 0 6px 0;
        font-size: 1.9rem;
        color: #FFFFFF;
    }
    .hero-card p {
        margin: 0;
        font-size: 0.98rem;
        opacity: 0.96;
    }
    div.stButton > button[kind="primary"] {
        background: linear-gradient(90deg, #2563EB, #4F46E5);
        border: none;
        border-radius: 10px;
        font-weight: 600;
    }
</style>
<div class="hero-card">
    <h1>🛡️ Job Application Scam Detector</h1>
    <p>Paste a job description, offer message, or link to check whether it is legitimate, suspicious, or a scam.</p>
</div>
""", unsafe_allow_html=True)

MODEL_PATH = os.path.join(REPO_ROOT, "models", "baseline_tfidf_lr.joblib")


@st.cache_resource
def load_model():
    if os.path.exists(MODEL_PATH):
        try:
            return joblib.load(MODEL_PATH)
        except Exception:
            return None
    return None


model = load_model()

SHORTENER_DOMAINS = (
    "bit.ly",
    "tinyurl.com",
    "t.me",
    "telegram.me",
    "wa.me",
    "cutt.ly",
    "rb.gy",
    "is.gd",
    "goo.gl",
    "ow.ly",
)

SUSPICIOUS_TLDS = (".tk", ".ml", ".ga", ".cf", ".gq", ".xyz", ".top", ".click", ".link", ".work")


def extract_urls(text):
    pattern = (
        r"(?:https?://|www\.)\S+"
        r"|\b(?:" + "|".join(re.escape(d) for d in SHORTENER_DOMAINS) + r")/\S+"
    )
    return re.findall(pattern, text.lower())


def check_red_flags(text):
    flags = []
    text_lower = text.lower()

    try:
        import red_flags
        if hasattr(red_flags, "find_red_flags"):
            flags.extend(red_flags.find_red_flags(text))
    except Exception:
        pass

    keywords = [
        "registration fee",
        "pay upfront",
        "wire transfer",
        "whatsapp only",
        "telegram",
        "no interview",
        "urgent hiring",
        "gmail.com",
        "yahoo.com",
        "earn daily",
        "bank details",
        "security deposit",
        "lottery",
    ]
    for kw in keywords:
        if kw in text_lower and kw not in flags:
            flags.append(kw)

    urls = extract_urls(text)
    if urls:
        flags.append("contains external link")
        for url in urls:
            if any(dom in url for dom in SHORTENER_DOMAINS):
                if "url shortener / chat link" not in flags:
                    flags.append("url shortener / chat link")
            if "docs.google.com/forms" in url or "forms.gle" in url:
                if "google form application link" not in flags:
                    flags.append("google form application link")
            if any(tld in url for tld in SUSPICIOUS_TLDS):
                if "suspicious domain extension" not in flags:
                    flags.append("suspicious domain extension")
            if re.search(r"https?://\d+\.\d+\.\d+\.\d+", url):
                if "raw ip-address link" not in flags:
                    flags.append("raw ip-address link")

    return flags


def compute_risk_score(text, model_prob, flags, url_findings=None):
    score = (model_prob * 100.0) if model_prob is not None else 20.0

    urls = extract_urls(text)
    stripped = text.strip()
    is_link_only = bool(urls) and len(stripped.split()) <= 3

    is_google_form = any(
        ("forms.gle" in u) or ("docs.google.com/forms" in u) for u in urls
    )
    is_academic_or_gov = any(
        re.search(r"\.(?:edu|ac\.in|gov\.in)(?:/|$)", u) for u in urls
    )

    if is_link_only:
        floor = 40.0 if is_google_form else 58.0
        score = max(score, floor)

    if is_academic_or_gov:
        score = max(0.0, score - 20.0)

    flag_bonus = min(len(flags) * 10.0, 30.0)
    score = min(100.0, score + flag_bonus)

    if url_findings:
        delta_sum = sum(float(item.get("risk_delta", 0.0)) for item in url_findings)
        score = max(0.0, min(100.0, score + (delta_sum * 100.0)))

    return round(score, 1)


job_text = st.text_area(
    "Paste Job Description / Offer Message / Link:",
    height=200,
    placeholder="e.g., Urgent hiring! Apply here: https://bit.ly/fake-job or pay ₹500 registration fee...",
)

if st.button("Analyze Job Posting", type="primary"):
    if not job_text.strip():
        st.warning("Please paste a job description or link first.")
    else:
        flags = check_red_flags(job_text)
        url_findings = analyze_text_urls(job_text) if callable(analyze_text_urls) else []
        model_prob = None
        model_used = False

        if model is not None:
            try:
                if hasattr(model, "predict_proba"):
                    model_prob = float(model.predict_proba([job_text])[0][1])
                else:
                    pred = int(model.predict([job_text])[0])
                    model_prob = 0.85 if pred == 1 else 0.20
                model_used = True
            except Exception:
                st.info("ML model could not run in this environment; using rule-based fallback.")
        else:
            st.info("ML model not loaded; using rule-based check results:")

        risk_score = compute_risk_score(job_text, model_prob, flags, url_findings=url_findings)

        if risk_score >= 70:
            st.error(f"🚨 **Potential SCAM / Fake Job Detected!** (Risk Score: {risk_score}%)")
        elif risk_score >= 45:
            st.warning(f"⚠️ **Suspicious / Needs Verification** (Risk Score: {risk_score}%)")
        else:
            st.success(f"✅ **Looks Legitimate / Real Job.** (Risk Score: {risk_score}%)")

        if model_used and model_prob is not None:
            st.caption(f"ML model scam probability: {model_prob * 100:.1f}% | Combined with link, URL & keyword checks.")

        if flags:
            st.subheader("🚩 Red Flags Found:")
            for f in flags:
                st.markdown(f"- `{f}`")
        else:
            st.write("No obvious red-flag keywords or suspicious links detected.")

        if url_findings:
            st.subheader("🔗 URL Risk Analysis:")
            for item in url_findings:
                url_label = str(item.get("url", "unknown")).strip()
                delta = item.get("risk_delta", 0)
                reasons = item.get("reasons") or []
                if item.get("is_trusted"):
                    st.success(f"{url_label} — Trusted domain (delta: {delta})")
                else:
                    reason_text = ", ".join(reasons) if reasons else "flagged by URL analyzer"
                    st.warning(f"{url_label} — {reason_text} (delta: {delta})")
