"""Streamlit app: an adaptive revision trainer for AQA organic synthesis.

Run it with:  streamlit run app.py
"""

import streamlit as st

from trainer.data_loader import load_data

st.set_page_config(page_title="Organic Synthesis Trainer", page_icon="⚗️")
st.title("Organic Synthesis Trainer")

data = load_data()
st.write(f"Loaded {len(data['nodes'])} functional groups and {len(data['reactions'])} reactions.")
