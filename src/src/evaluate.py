import glob
import json
import os
import joblib
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, f1_score, precision_score, recall_score

DATA_DIR = "data/processed"
MODEL_PATH = "models/baseline_tfidf_lr.joblib"
OUT_PATH = "models/metrics.json"


def find_dataset():
    files = glob.glob(os.path.join(DATA_DIR, "*.csv")) + glob.glob(os.path.join(DATA_DIR, "*.parquet"))
    if not files:
        raise FileNotFoundError(f"No dataset found in {DATA_DIR}")
    return files[0]


def main():
    dataset_path = find_dataset()
    df = pd.read_csv(dataset_path) if dataset_path.endswith(".csv") else pd.read_parquet(dataset_path)

    text_col = next((c for c in ["text", "description", "job_description", "content"] if c in df.columns), None)
    label_col = next((c for c in ["label", "fraudulent", "is_scam", "target"] if c in df.columns), None)
    if not text_col or not label_col:
        raise ValueError(f"Could not detect text/label columns in {list(df.columns)}")

    X = df[text_col].fillna("").astype(str)
    y = df[label_col].astype(int)

    model = joblib.load(MODEL_PATH)
    preds = model.predict(X)

    metrics = {
        "dataset": dataset_path,
        "rows": int(len(df)),
        "precision": round(float(precision_score(y, preds, zero_division=0)), 4),
        "recall": round(float(recall_score(y, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y, preds, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y, preds).tolist(),
    }

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(json.dumps(metrics, indent=2))
    print(classification_report(y, preds, zero_division=0))


if __name__ == "__main__":
    main()
