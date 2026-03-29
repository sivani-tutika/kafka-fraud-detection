# 💳 Kafka Fraud Detection

This project simulates real-time transaction streaming with Apache Kafka and provides a baseline machine-learning fraud scoring pipeline.

## 📦 What is included

- **Kafka transaction producer** that streams sampled transactions from a CSV file.
- **Rule-based consumer** (`transaction_consumer.py`) for simple baseline heuristics.
- **Model-based consumer** (`model_consumer.py`) that scores each transaction with a trained ML model.
- **Streamlit dashboard** (`dashboard.py`) to monitor fraud events and model output.

## 🚀 Quick start

### 1) Start Kafka locally

```bash
docker compose up -d
```

### 2) Install dependencies

```bash
pip install -r requirements.txt
```

### 3) Prepare dataset

Place the PaySim dataset file at:

```text
data/transactions.csv
```

Dataset source: https://www.kaggle.com/datasets/ealaxi/paysim1

### 4) Train baseline model

```bash
python train_model.py --data-path data/transactions.csv --model-dir models --model-version fraud_model_v1
```

This generates:

- `models/fraud_model_v1.joblib`
- `models/fraud_model_v1_metrics.json`

### 5) Run streaming components (separate terminals)

```bash
python transaction_generator.py
```

```bash
python model_consumer.py --model-path models/fraud_model_v1.joblib --model-version fraud_model_v1 --threshold 0.5
```

```bash
streamlit run dashboard.py
```

## 🧱 Project structure

```text
├── dashboard.py
├── docker-compose.yml
├── model_consumer.py
├── readme.md
├── requirements.txt
├── train_model.py
├── transaction_consumer.py
└── transaction_generator.py
```

## 🔭 Next improvements

- Add feature store-like transformations for online/offline consistency.
- Add Kafka output topic for scored transactions.
- Track model drift and automate retraining.
- Replace CSV logging with a durable datastore.
