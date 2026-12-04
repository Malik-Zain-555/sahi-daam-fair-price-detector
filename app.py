from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

MODEL_PATH = Path(__file__).parent / "models" / "model.joblib"
THRESHOLD = 15  # % difference that counts as over/under priced
MODEL_ERROR = 16  # model's average error (MAPE) on unseen test data


@st.cache_resource
def load_model():
    bundle = joblib.load(MODEL_PATH)
    return bundle["model"], bundle["loc_map"]


def predict_price(model, loc_map, area, beds, baths, location):
    row = pd.DataFrame([{
        "Area (Marla)": area,
        "final_loc": location,
        "loc_type": loc_map[location],
        "beds": beds,
        "baths": baths,
    }])
    return float(np.expm1(model.predict(row))[0])


def lakh_to_text(value):
    """Show a price in Lakh and Crore."""
    return f"{value:,.0f} Lakh ({value / 100:,.2f} Crore)"


st.set_page_config(page_title="Sahi Daam", page_icon="🏠")
st.title("🏠 Sahi Daam: Fair Price Detector")
st.write(
    "Islamabad ke ghar ka asking price daalo, aur dekho ke wo "
    "**sahi hai, zyada hai ya kam hai**."
)

model, loc_map = load_model()
locations = sorted(loc_map.keys())

col1, col2 = st.columns(2)
with col1:
    location = st.selectbox("Location", locations)
    area = st.number_input("Area (Marla)  [1 Kanal = 20 Marla]",
                           min_value=2.0, max_value=200.0, value=10.0, step=0.5)
with col2:
    beds = st.number_input("Bedrooms", min_value=1, max_value=11, value=5)
    baths = st.number_input("Bathrooms", min_value=1, max_value=10, value=5)

asking = st.number_input("Asking price (Lakh)  [100 Lakh = 1 Crore]",
                         min_value=1.0, value=500.0, step=10.0)

if st.button("Check price"):
    predicted = predict_price(model, loc_map, area, beds, baths, location)
    diff = (asking - predicted) / predicted * 100

    st.subheader("Result")
    st.write(f"**Predicted fair price:** {lakh_to_text(predicted)}")
    st.write(f"**Asking price:** {lakh_to_text(asking)}")
    st.write(f"**Difference:** {diff:+.1f}%")

    if diff > THRESHOLD:
        st.error(f"Overpriced: asking price predicted price se {diff:.1f}% zyada hai.")
    elif diff < -THRESHOLD:
        st.success(f"Underpriced: asking price predicted price se {abs(diff):.1f}% kam hai.")
    else:
        st.info("Fair: asking price predicted price ke qareeb hai.")

    low = predicted * (1 - MODEL_ERROR / 100)
    high = predicted * (1 + MODEL_ERROR / 100)
    st.caption(
        f"Model ki average ghalti lagbhag {MODEL_ERROR}% hai, to sahi price "
        f"{low:,.0f} se {high:,.0f} Lakh ke beech bhi ho sakta hai."
    )

st.divider()
st.caption(
    "Data: zameen.com ke asking prices (sale), Islamabad. Ye sirf andaza hai, "
    "asal sale price nahi. Learning project."
)
