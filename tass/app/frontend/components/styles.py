"""Shared CSS styles for frontend pages."""

import streamlit as st

# Shared CSS for consistent styling across pages
SHARED_CSS = """
<style>
.flight-card {
    background-color: #1E2129;
    border-radius: 10px;
    padding: 20px;
    margin-bottom: 15px;
    border-left: 5px solid #007BFF;
    transition: transform 0.2s;
    color: #ECF0F1;
}
.flight-card:hover {
    transform: scale(1.01);
    border-left: 5px solid #00D1FF;
}
.price-tag {
    font-size: 24px;
    font-weight: bold;
    color: #2ECC71;
}
.wjp-badge {
    background-color: #007BFF;
    color: white;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 14px;
    font-weight: 500;
}
.route-text {
    font-size: 18px;
    font-weight: 500;
    color: #ECF0F1;
}
.airport-badge {
    background-color: #34495E;
    color: #ECF0F1;
    padding: 4px 10px;
    border-radius: 6px;
    border: 1px solid #4B6584;
    font-family: 'Source Sans Pro', sans-serif;
    font-weight: 600;
    display: inline-block;
}
.route-arrow {
    color: #F1C40F;
    font-weight: bold;
    margin: 0 8px;
    font-size: 20px;
    vertical-align: middle;
}
.map-container {
    border-radius: 10px;
    box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    overflow: hidden;
    margin: 20px 0;
}
</style>
"""


def apply_styles() -> None:
    """Apply shared CSS styles to the current page."""
    st.markdown(SHARED_CSS, unsafe_allow_html=True)
