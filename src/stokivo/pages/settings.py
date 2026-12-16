import streamlit as st
from stokivo.ui.components import page_heading

def render(settings) -> None:
    page_heading("Settings","Business details and application configuration.")
    st.markdown("#### Workspace")
    st.text_input("Business name",value="Green Basket Market")
    st.text_input("Primary branch",value="Main branch")
    st.selectbox("Currency",["PKR — Pakistani Rupee","USD — US Dollar","GBP — British Pound"])
    st.selectbox("Timezone",["Asia/Karachi","UTC","Asia/Dubai"])
    st.markdown("#### Connection")
    if settings.supabase_ready:
        st.success("Supabase credentials are configured. Authentication and business membership are still pending.")
    else:
        st.warning("Supabase is not configured. The app is running in sample-data mode.")
    st.caption("Keep credentials in Streamlit secrets or environment variables. Never expose service-role keys.")
