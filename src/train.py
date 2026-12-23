import glob
import json
import os
import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

DATA_DIR = "data/processed"
OUT_MODEL = "models/baseline_tfidf_lr.joblib"
OUT_REPORT = "models/model_comparison.json"


def load_dataset() -> pd.DataFrame:
    files = sorted(
        glob.glob(os.path.join(DATA_DIR, "*.csv"))
        + glob.glob(os.path.join(DATA_DIR, "*.parquet"))
    )
    if not files:
        raise FileNotFoundError(f"No dataset found in {DATA_DIR}")
    path = files[0]
    return pd.read_csv(path) if path.endswith(".csv") else pd.read_parquet(path)


def build_features() -> FeatureUnion:
    return FeatureUnion(
        [
            ("word", TfidfVectorizer(ngram_range=(1, 2), max_features=25000, sublinear_tf=True)),
            ("char_wb", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=25000)),
        ]
    )


def main():
    df = load_dataset()
    text_col = next((c for c in ["text", "description", "job_description", "content"] if c in df.columns), None)
    label_col = next((c for c in ["label", "fraudulent", "is_scam", "target"] if c in df.columns), None)
    if not text_col or not label_col:
        raise ValueError(f"Missing text/label columns in {list(df.columns)}")

    X = df[text_col].fillna("").astype(str)
    y = df[label_col].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    candidates = {
        "tfidf_logreg": Pipeline([("feats", build_features()), ("clf", LogisticRegression(max_iter=1000))]),
        "tfidf_linearsvc": Pipeline([("feats", build_features()), ("clf", LinearSVC())]),
    }

    results = {}
    best_name = None
    best_f1 = -1.0
    best_pipe = None

    for name, pipe in candidates.items():
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        metrics = {
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
            "f1": round(float(f1_score(y_test, preds, zero_division=0)), 4),
        }
        results[name] = metrics
        if metrics["f1"] > best_f1:
            best_f1 = metrics["f1"]
            best_name = name
            best_pipe = pipe

    os.makedirs("models", exist_ok=True)
    joblib.dump(best_pipe, OUT_MODEL)

    report = {"best_model": best_name, "test_rows": int(len(y_test)), "models": results}
    with open(OUT_REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
