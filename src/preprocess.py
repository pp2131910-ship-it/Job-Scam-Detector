import os
import pandas as pd

os.makedirs("data/processed", exist_ok=True)
df = pd.read_csv("data/raw/fake_job_postings.csv")

cols = ["title", "location", "department", "company_profile", "description", "requirements", "benefits"]
for c in cols:
    df[c] = df[c].fillna("") if c in df.columns else ""

df["text"] = (
    df["title"] + " " + df["location"] + " " + df["department"] + " " +
    df["company_profile"] + " " + df["description"] + " " + df["requirements"] + " " + df["benefits"]
).str.strip()

df = df[["text", "fraudulent"]].dropna(subset=["fraudulent"]).sample(frac=1, random_state=42).reset_index(drop=True)
split_idx = int(len(df) * 0.8)
train_df = df.iloc[:split_idx]
test_df = df.iloc[split_idx:]

train_df.to_csv("data/processed/train.csv", index=False)
test_df.to_csv("data/processed/test.csv", index=False)
print("Saved:", len(train_df), "train rows,", len(test_df), "test rows")