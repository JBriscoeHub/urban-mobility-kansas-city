import streamlit as st

# Configure application

st.set_page_config(page_title="Urban Mobility Platform", page_icon="🚍", layout="wide")

# Application navigation

pages = [
    st.Page("pages/overview.py", 
            title="Overview", 
            icon="🏠", 
            default=True
        ),

        st.Page(
            "pages/live_tracking.py",
            title="Live Tracking",
            icon="🚌"
        ),

        st.Page(
            "pages/analytics.py",
            title="Analytics",
            icon="📊"
        )

    ]

# Display selected page
page = st.navigation(pages)

page.run()