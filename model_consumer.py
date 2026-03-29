import argparse
import json
import os
import time
from pathlib import Path

import joblib
import pandas as pd
from kafka import KafkaConsumer


FEATURE_COLUMNS = ["amount", "old_balance", "new_balance", "type"]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Kafka ML fraud inference consumer")
    parser.add_argument("--model-path", default=os.path.join("models", "fraud_model_v1.joblib"))
    parser.add_argument("--model-version", default="fraud_model_v1")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--log-file", default="fraud_log.csv")
    return parser.parse_args()


def ensure_log_file(log_file: str) -> None:
    if not os.path.exists(log_file):
        pd.DataFrame(
            columns=[
                "txn_id",
                "type",
                "amount",
                "fraud_score",
                "predicted_fraud",
                "model_version",
                "reason",
                "event_ts",
            ]
        ).to_csv(log_file, index=False)


def prepare_features(txn: dict) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "amount": float(txn.get("amount", 0.0)),
                "oldbalanceOrg": float(txn.get("old_balance", 0.0)),
                "newbalanceOrig": float(txn.get("new_balance", 0.0)),
                "type": txn.get("type", "TRANSFER"),
            }
        ]
    )


def main() -> None:
    args = parse_args()
    model_path = Path(args.model_path)

    if not model_path.exists():
        raise FileNotFoundError(
            f"Model file not found at '{model_path}'. Run train_model.py first."
        )

    pipeline = joblib.load(model_path)
    ensure_log_file(args.log_file)

    consumer = KafkaConsumer(
        "transactions",
        bootstrap_servers="localhost:9092",
        auto_offset_reset="earliest",
        enable_auto_commit=True,
        group_id="fraud-model-scorer",
        value_deserializer=lambda x: json.loads(x.decode("utf-8")),
    )

    print("🤖 Listening for transactions and scoring with ML model...\n")

    for message in consumer:
        txn = message.value

        try:
            features = prepare_features(txn)
            fraud_score = float(pipeline.predict_proba(features)[0][1])
            predicted_fraud = int(fraud_score >= args.threshold)

            if predicted_fraud:
                reason = f"Score {fraud_score:.3f} >= threshold {args.threshold:.2f}"
            else:
                reason = f"Score {fraud_score:.3f} < threshold {args.threshold:.2f}"

            log_df = pd.DataFrame(
                [
                    {
                        "txn_id": txn.get("txn_id", "unknown"),
                        "type": txn.get("type", "unknown"),
                        "amount": float(txn.get("amount", 0.0)),
                        "fraud_score": fraud_score,
                        "predicted_fraud": predicted_fraud,
                        "model_version": args.model_version,
                        "reason": reason,
                        "event_ts": time.time(),
                    }
                ]
            )
            log_df.to_csv(args.log_file, mode="a", header=False, index=False)

            print(
                f"txn={txn.get('txn_id', 'unknown')} score={fraud_score:.3f} predicted_fraud={predicted_fraud}"
            )
        except Exception as exc:  # noqa: BLE001 - keep consumer alive in baseline implementation
            print(f"⚠️ Failed to process transaction: {txn} | error={exc}")


if __name__ == "__main__":
    main()
