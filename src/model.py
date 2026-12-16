"""Model: predict whether an incident leads to an arrest, using logistic regression."""
import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src.db import read_table

TARGET = "arrested"
CATEGORICAL = ["crime_type", "location_group", "season", "hour", "district"]
BINARY = ["police_initiated", "domestic", "is_weekend", "is_weekend_night", "default_time"]
# Never used as features: arrested (the answer), id, occurred_at,
# primary_type (replaced by crime_type), or coordinates.

TEST_START = "2025-10-01"   # train on Jan-Sep, test on Oct-Dec
MODELS_DIR = Path("models")
REPORTS_DIR = Path("reports")


def build_pipeline() -> Pipeline:
    """One-hot encode categories, pass 0/1 flags through, then fit logistic regression."""
    preprocess = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ("flag", "passthrough", BINARY),
    ])
    model = LogisticRegression(max_iter=1000, class_weight="balanced")
    return Pipeline([("preprocess", preprocess), ("model", model)])


def coefficients(pipe: Pipeline) -> pd.Series:
    """Each feature's learned weight: positive pushes toward arrest, negative away."""
    names = pipe.named_steps["preprocess"].get_feature_names_out()
    weights = pipe.named_steps["model"].coef_[0]
    return pd.Series(weights, index=names).sort_values()


def train() -> dict:
    df = read_table("crimes_clean", "analytics")
    is_test = df["occurred_at"] >= TEST_START
    features = CATEGORICAL + BINARY
    X_train, y_train = df.loc[~is_test, features], df.loc[~is_test, TARGET]
    X_test, y_test = df.loc[is_test, features], df.loc[is_test, TARGET]
    print(f"  train: {len(X_train):,} rows (Jan-Sep)   test: {len(X_test):,} rows (Oct-Dec)")

    pipe = build_pipeline().fit(X_train, y_train)
    proba = pipe.predict_proba(X_test)[:, 1]
    preds = pipe.predict(X_test)

    report = classification_report(y_test, preds, output_dict=True)
    metrics = {
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "test_arrest_rate": float(y_test.mean()),
        "baseline_accuracy_always_no_arrest": float(1 - y_test.mean()),
        "model_accuracy": float(report["accuracy"]),
        "model_roc_auc": float(roc_auc_score(y_test, proba)),
        "police_initiated_only_roc_auc": float(roc_auc_score(y_test, X_test["police_initiated"])),
        "arrest_precision": float(report["1"]["precision"]),
        "arrest_recall": float(report["1"]["recall"]),
    }

    print("\n  --- Results on Oct-Dec test set ---")
    for name, value in metrics.items():
        print(f"  {name:38s} {value:,.3f}" if isinstance(value, float) else f"  {name:38s} {value:,}")

    tn, fp, fn, tp = confusion_matrix(y_test, preds).ravel()
    print(f"\n  arrests caught: {tp:,}   arrests missed: {fn:,}")
    print(f"  false alarms:   {fp:,}   correct no-arrest: {tn:,}")

    coefs = coefficients(pipe)
    print("\n  Strongest pushes TOWARD arrest:")
    print(coefs.tail(10)[::-1].round(2).to_string())
    print("\n  Strongest pushes AWAY from arrest:")
    print(coefs.head(10).round(2).to_string())

    MODELS_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    joblib.dump(pipe, MODELS_DIR / "arrest_model.joblib")
    (REPORTS_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print("\n  saved models/arrest_model.joblib and reports/metrics.json")
    return metrics


if __name__ == "__main__":
    train()