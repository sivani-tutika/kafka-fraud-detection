import argparse
import json
import os
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


NUMERIC_FEATURES = ["amount", "oldbalanceOrg", "newbalanceOrig"]
CATEGORICAL_FEATURES = ["type"]
TARGET = "isFraud"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train baseline fraud model")
    parser.add_argument("--data-path", default=os.path.join("data", "transactions.csv"))
    parser.add_argument("--model-dir", default="models")
    parser.add_argument("--model-version", default="fraud_model_v1")
    parser.add_argument("--threshold", type=float, default=0.5)
    return parser.parse_args()


def validate_columns(df: pd.DataFrame) -> None:
    required = set(NUMERIC_FEATURES + CATEGORICAL_FEATURES + [TARGET])
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns in dataset: {sorted(missing)}")


def build_pipeline() -> Pipeline:
    numeric_transformer = Pipeline(
        steps=[("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )

    model = LogisticRegression(max_iter=200, class_weight="balanced")

    return Pipeline(steps=[("preprocessor", preprocessor), ("classifier", model)])


def main() -> None:
    args = parse_args()

    df = pd.read_csv(args.data_path)
    validate_columns(df)

    X = df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    y = df[TARGET].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train)

    probs = pipeline.predict_proba(X_test)[:, 1]
    preds = (probs >= args.threshold).astype(int)

    metrics = {
        "model_version": args.model_version,
        "threshold": args.threshold,
        "roc_auc": float(roc_auc_score(y_test, probs)),
        "average_precision": float(average_precision_score(y_test, probs)),
        "classification_report": classification_report(y_test, preds, output_dict=True),
        "features": {
            "numeric": NUMERIC_FEATURES,
            "categorical": CATEGORICAL_FEATURES,
        },
    }

    model_dir = Path(args.model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)

    model_path = model_dir / f"{args.model_version}.joblib"
    metrics_path = model_dir / f"{args.model_version}_metrics.json"

    joblib.dump(pipeline, model_path)
    with metrics_path.open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print(f"Saved model: {model_path}")
    print(f"Saved metrics: {metrics_path}")
    print(
        f"ROC-AUC: {metrics['roc_auc']:.4f} | AP: {metrics['average_precision']:.4f} | Threshold: {args.threshold}"
    )


if __name__ == "__main__":
    main()
