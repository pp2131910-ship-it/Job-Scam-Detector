import os
import sys
import joblib
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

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
    <p>Paste a job description or offer message to check whether it is legitimate or a scam, along with red flags.</p>
</div>
""", unsafe_allow_html=True)

MODEL_PATH = os.path.join("models", "baseline_tfidf_lr.joblib")


@st.cache_resource
def load_model():
    if os.path.exists(MODEL_PATH):
        try:
            return joblib.load(MODEL_PATH)
        except Exception:
            return None
    return None


model = load_model()


def check_red_flags(text):
    try:
        import red_flags
        if hasattr(red_flags, "find_red_flags"):
            return red_flags.find_red_flags(text)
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
    text_lower = text.lower()
    return [kw for kw in keywords if kw in text_lower]


job_text = st.text_area(
    "Paste Job Description / Offer Message:",
    height=200,
    placeholder="e.g., Urgent hiring! Earn ₹50,000/month with no interview. Pay ₹500 registration fee...",
)

if st.button("Analyze Job Posting", type="primary"):
    if not job_text.strip():
        st.warning("Please paste a job description first.")
    else:
        flags = check_red_flags(job_text)

        if model is not None:
            try:
                pred = model.predict([job_text])[0]
                prob = None
                if hasattr(model, "predict_proba"):
                    prob = model.predict_proba([job_text])[0][1] * 100

                if pred == 1:
                    msg = "**Potential SCAM / Fake Job Detected!**"
                    if prob is not None:
                        msg += f" (Scam Confidence: {prob:.1f}%)"
                    st.error(msg)
                else:
                    msg = "**Looks Legitimate / Real Job.**"
                    if prob is not None:
                        msg += f" (Scam Risk: {prob:.1f}%)"
                    st.success(msg)
            except Exception:
                st.info("ML model could not run in this environment; using rule-based fallback.")
        else:
            st.info("ML model not loaded; using rule-based check results:")

        if flags:
            st.subheader("🚩 Red Flags Found:")
            for f in flags:
                st.markdown(f"- `{f}`")
        else:
            st.write("No obvious red-flag keywords detected.")
