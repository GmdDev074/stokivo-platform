import streamlit as st

def load_styles() -> None:
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
    :root{--ink:#202722;--muted:#737D75;--line:#E8EBE5;--paper:#F7F7F3;--green:#315C4C}
    html,body,[class*="css"]{font-family:'DM Sans',sans-serif;color:var(--ink)}
    .stApp{background:var(--paper)}
    h1,h2,h3,h4{font-family:'Manrope',sans-serif!important;letter-spacing:-.035em;color:var(--ink)}
    [data-testid="stSidebar"]{background:#F0F1EB;border-right:1px solid var(--line)}
    .block-container{padding-top:1.6rem;padding-bottom:3rem;max-width:1440px}
    [data-testid="stMetric"]{background:#fff;border:1px solid var(--line);padding:17px 19px;border-radius:13px;box-shadow:0 2px 8px rgba(31,43,34,.025)}
    [data-testid="stMetricLabel"]{color:var(--muted);font-size:.82rem}
    [data-testid="stMetricValue"]{font-family:'Manrope',sans-serif;font-weight:700;letter-spacing:-.04em}
    .eyebrow{text-transform:uppercase;letter-spacing:.12em;color:#718078;font-size:.69rem;font-weight:700}
    .page-title{font-family:'Manrope',sans-serif;font-size:2rem;line-height:1.15;font-weight:800;letter-spacing:-.055em;margin:.2rem 0 .35rem}
    .page-subtitle{color:#737D75;font-size:.94rem;margin:0 0 1.4rem}
    .surface{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px 18px}
    .demo-note{background:#F4EFE4;border:1px solid #E9DFC9;color:#765D35;padding:10px 13px;border-radius:9px;font-size:.82rem;margin:0 0 1.1rem}
    .stButton>button,.stDownloadButton>button{border-radius:9px;font-weight:600;min-height:2.55rem}
    .stButton>button[kind="primary"]{background:var(--green);border-color:var(--green)}
    @media(max-width:700px){.block-container{padding:1rem 1rem 2rem}.page-title{font-size:1.65rem}}
    </style>
    """, unsafe_allow_html=True)
