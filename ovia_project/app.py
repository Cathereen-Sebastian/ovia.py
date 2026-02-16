import streamlit as st
import pandas as pd
from datetime import date
import os

# ------------------ PAGE CONFIG ------------------
st.set_page_config(page_title="Ovia Dashboard", layout="wide")
st.title("Ovia – Daily Symptom Tracker")
st.write("Log your symptoms daily and track trends over time.")

# ------------------ DATA DIRECTORY ------------------
DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

# ------------------ HELPER FUNCTIONS ------------------
def load_user_data(path):
    """Load CSV data safely and parse 'date' column."""
    if os.path.exists(path):
        df = pd.read_csv(path)
        if "date" in df.columns:
            try:
                df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d")
            except ValueError:
                df["date"] = pd.to_datetime(df["date"], infer_datetime_format=True, errors="coerce")
        return df
    return pd.DataFrame(columns=["date", "pain", "fatigue", "mood", "sleep", "appetite"])

def calculate_dynamic_baseline(df):
    """Dynamic baseline: average of all previous entries, or current if first entry."""
    if df.empty:
        return None
    return df[["pain", "fatigue", "mood", "sleep", "appetite"]].mean()

def get_alert_color(diff):
    """Return color code for deviation."""
    if abs(diff) >= 2:
        return "red"
    elif abs(diff) >= 1:
        return "orange"
    else:
        return "green"

# ------------------ USER INPUT ------------------
username = st.text_input("Enter your name").strip()
log_date = st.date_input("Date", date.today())
log_date_dt = pd.to_datetime(log_date)

st.subheader("Rate your symptoms (0 = none, 10 = severe)")
col1, col2 = st.columns(2)
with col1:
    pain = st.slider("Pain", 0, 10, 0)
    fatigue = st.slider("Fatigue", 0, 10, 0)
    mood = st.slider("Mood", 0, 10, 5)
with col2:
    sleep = st.slider("Sleep Quality", 0, 10, 5)
    appetite = st.slider("Appetite", 0, 10, 5)

current_input = {
    "pain": pain,
    "fatigue": fatigue,
    "mood": mood,
    "sleep": sleep,
    "appetite": appetite
}

# ------------------ DATA PROCESSING ------------------
if username:
    file_path = os.path.join(DATA_DIR, f"{username}.csv")
    df = load_user_data(file_path)

    if st.button("Submit"):
        new_entry = {"date": log_date_dt, **current_input}
        if not df.empty and log_date_dt in df["date"].values:
            df.loc[df["date"] == log_date_dt, list(current_input.keys())] = list(current_input.values())
            st.success(f"Entry for {log_date} updated!")
        else:
            df = pd.concat([df, pd.DataFrame([new_entry])], ignore_index=True)
            st.success("Daily symptoms saved!")
        df.to_csv(file_path, index=False)

    if not df.empty:
        df = df.sort_values("date")

        st.divider()
        st.subheader("Your Daily Feedback")

        # Dynamic baseline: average of previous entries
        past_df = df[df["date"] < log_date_dt]
        baseline = calculate_dynamic_baseline(past_df)

        if baseline is None:
            baseline = pd.Series({k:v for k,v in current_input.items()})  # Use current input as baseline for first entry

        # ------------------ VISUAL CARDS ------------------
        st.write("### Symptom Analysis")
        card_cols = st.columns(5)
        for i, symptom in enumerate(current_input.keys()):
            diff = current_input[symptom] - baseline[symptom]
            color = get_alert_color(diff)
            symbol = "➖"
            if diff >= 2:
                symbol = "🔺"
            elif diff <= -2:
                symbol = "🔻"
            with card_cols[i]:
                st.markdown(
                    f"<div style='border:2px solid {color}; border-radius:10px; padding:10px; text-align:center'>"
                    f"<h3>{symptom.capitalize()}</h3>"
                    f"<p style='color:{color}; font-size:20px'>{symbol} {current_input[symptom]:.1f}</p>"
                    f"<small>Baseline: {baseline[symptom]:.1f}</small></div>",
                    unsafe_allow_html=True
                )

        # ------------------ SELECTABLE TREND CHART ------------------
        st.divider()
        st.subheader("Symptom Trend Over Time")
        symptom_to_plot = st.selectbox(
            "Select symptom to view trend",
            ["pain", "fatigue", "mood", "sleep", "appetite"]
        )

        chart_data = df.set_index("date")[[symptom_to_plot]]
        st.line_chart(chart_data)

else:
    st.info("Please enter your name to start logging.")