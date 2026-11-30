import streamlit as st 
import pandas as pd

from services.data_service import get_demo_vehicle_positions

st.title("Urban Mobility Intelligence Platform")
st.subheader("Kansas City Transportation Overview")

st.write(
    "Monitor transportation activity, "
    "explore vehicle locations, and analyze "
    "mobility patterns across Kansas City."
)

vehicles = get_demo_vehicle_positions()
vehicles_df = pd.DataFrame(vehicles)

col1, col2, col3 = st.columns(3)

col1.metric("Vehicles in Sample", len(vehicles_df))
col2.metric("Routes in Sample", vehicles_df["route_id"].nunique())
col3.metric("Data Source", "Demo")

st.warning(
    "This prototype uses simulated vehicle locations, not live Kansas City transit data."
)