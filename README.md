# Job Scam Detector
**Live Demo:** https://job-scam-detector-dekpiytp4svkp5j4yymakm.streamlit.app/
## Architecture & Workaround
- **Preprocessing:** `src/preprocess.py` (14,304 train, 3,576 test rows)
- **Model Training:** Google Colab (`Untitled0.ipynb`, `models/baseline_tfidf_lr.joblib` — 96.7% accuracy, 0.8202 scam recall)
- **Local Inference Fallback:** `src/red_flags.py` (Windows Device Guard blocks local `scikit-learn` execution)
