import streamlit as st
from stokivo.ui.components import page_heading

def render(settings) -> None:
    page_heading("Expenses","Understand the day-to-day costs behind your business.")
    st.markdown('<div class="demo-note">Expense figures are illustrative. Entry and persistence will be enabled with the database workflow.</div>',unsafe_allow_html=True)
    a,b,c = st.columns(3)
    a.metric("This month","Rs 42,800")
    b.metric("Largest category","Utilities")
    c.metric("Recorded entries","18")
    st.markdown("#### Expense categories")
    st.dataframe([
        {"Category":"Rent","This month":18000},{"Category":"Utilities","This month":12500},
        {"Category":"Transport","This month":6300},{"Category":"Supplies","This month":6000},
    ],hide_index=True,use_container_width=True)
