import os

import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="Fraud Detection Dashboard", layout="wide")

st.title("💸 Real-Time Fraud Detection Dashboard")
st.markdown("Powered by Kafka, Python, Streamlit, and ML scoring")

# Sidebar: Refresh Interval Picker
with st.sidebar:
    st.header("⚙️ Settings")
    refresh_sec = st.slider("Refresh interval (seconds)", 2, 30, 5)

# Apply auto-refresh
st_autorefresh(interval=refresh_sec * 1000, key="auto_refresh")

log_file = "fraud_log.csv"

if not os.path.exists(log_file):
    st.warning("No fraud_log.csv found. Make sure the model consumer is running.")
else:
    df = pd.read_csv(log_file)

    total_rows = len(df)
    model_scored = "predicted_fraud" in df.columns

    if model_scored:
        fraud_count = int(df["predicted_fraud"].fillna(0).sum())
        avg_score = float(df["fraud_score"].fillna(0).mean()) if "fraud_score" in df.columns else 0.0

        col1, col2, col3 = st.columns(3)
        col1.metric("📦 Total Events", total_rows)
        col2.metric("🚨 Predicted Fraud", fraud_count)
        col3.metric("🎯 Avg Fraud Score", f"{avg_score:.3f}")

        if "fraud_score" in df.columns:
            st.subheader("📈 Fraud Score Distribution")
            st.bar_chart(df["fraud_score"])
    else:
        st.metric("🚨 Total Fraud Cases", total_rows)
        st.bar_chart(df["amount"])

    # Sidebar: Type filter
    with st.sidebar:
        st.header("🔍 Filters")
        type_filter = st.text_input("Filter by transaction type")
        only_predicted = st.checkbox("Only predicted fraud", value=False) if model_scored else False

    filtered_df = df.copy()
    if type_filter and "type" in filtered_df.columns:
        filtered_df = filtered_df[filtered_df["type"].astype(str).str.contains(type_filter, case=False)]

    if only_predicted and "predicted_fraud" in filtered_df.columns:
        filtered_df = filtered_df[filtered_df["predicted_fraud"] == 1]

    st.subheader("📋 Recent Fraud Logs")
    st.dataframe(filtered_df.tail(50), use_container_width=True)
