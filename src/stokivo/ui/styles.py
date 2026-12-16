import streamlit as st


def load_styles() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

        :root {
            --ink: #202722;
            --muted: #737D75;
            --line: #E8EBE5;
            --paper: #F7F7F3;
            --green: #315C4C;
            --green-dark: #254839;
        }

        html, body, [class*="css"] {
            font-family: 'DM Sans', sans-serif;
            color: var(--ink);
        }
        .stApp { background: var(--paper); }
        h1, h2, h3, h4 {
            font-family: 'Manrope', sans-serif !important;
            letter-spacing: -.035em;
            color: var(--ink);
        }
        [data-testid="stSidebar"] {
            background: #F0F1EB;
            border-right: 1px solid var(--line);
        }
        .block-container {
            width: 100%;
            max-width: 1440px;
            padding: 1.6rem clamp(1.1rem, 3vw, 2.6rem) 3rem;
        }
        [data-testid="stMetric"] {
            background: #fff;
            border: 1px solid var(--line);
            padding: 17px 19px;
            border-radius: 13px;
            box-shadow: 0 2px 8px rgba(31,43,34,.025);
            min-width: 0;
        }
        [data-testid="stMetricLabel"] { color: var(--muted); font-size: .82rem; }
        [data-testid="stMetricValue"] {
            font-family: 'Manrope', sans-serif;
            font-weight: 700;
            letter-spacing: -.04em;
            overflow-wrap: anywhere;
        }
        .eyebrow {
            text-transform: uppercase;
            letter-spacing: .12em;
            color: #718078;
            font-size: .69rem;
            font-weight: 700;
        }
        .page-title {
            font-family: 'Manrope', sans-serif;
            font-size: clamp(1.55rem, 3vw, 2rem);
            line-height: 1.15;
            font-weight: 800;
            letter-spacing: -.055em;
            margin: .2rem 0 .35rem;
            overflow-wrap: anywhere;
        }
        .page-subtitle {
            color: #737D75;
            font-size: .94rem;
            margin: 0 0 1.4rem;
        }
        .surface {
            background: #fff;
            border: 1px solid var(--line);
            border-radius: 14px;
            padding: 16px 18px;
        }
        .demo-note {
            background: #F4EFE4;
            border: 1px solid #E9DFC9;
            color: #765D35;
            padding: 10px 13px;
            border-radius: 9px;
            font-size: .82rem;
            margin: 0 0 1.1rem;
        }
        .stButton > button, .stDownloadButton > button,
        [data-testid="stFormSubmitButton"] > button {
            border-radius: 9px;
            font-weight: 600;
            min-height: 2.55rem;
            white-space: normal;
        }
        .stButton > button[kind="primary"],
        [data-testid="stFormSubmitButton"] > button[kind="primary"] {
            background: var(--green);
            border-color: var(--green);
        }
        .stButton > button[kind="primary"]:hover,
        [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {
            background: var(--green-dark);
            border-color: var(--green-dark);
        }

        /* Focused, centered authentication surface */
        .st-key-auth-page {
            width: min(100%, 500px);
            margin: clamp(1.25rem, 5vh, 3.5rem) auto 2rem;
            padding: clamp(1.25rem, 4vw, 2.15rem);
            background: #fff;
            border: 1px solid #E9ECE6;
            border-radius: 20px;
            box-shadow: 0 18px 55px rgba(35, 51, 40, .075);
        }
        .auth-brand {
            color: #263D32;
            font: 800 1.55rem 'Manrope', sans-serif;
            letter-spacing: -.07em;
            text-align: center;
            margin-bottom: 1.3rem;
        }
        .auth-brand span { color: #9AAB9E; }
        .auth-eyebrow {
            color: #718078;
            font-size: .66rem;
            font-weight: 700;
            letter-spacing: .15em;
            text-align: center;
            margin-bottom: .55rem;
        }
        .auth-title {
            text-align: center;
            font-size: clamp(1.55rem, 4vw, 1.9rem);
            line-height: 1.15;
            letter-spacing: -.055em;
            margin: 0 auto .55rem;
            max-width: 390px;
        }
        .auth-description {
            color: var(--muted);
            text-align: center;
            font-size: .9rem;
            line-height: 1.5;
            margin: 0 auto 1.25rem;
            max-width: 370px;
        }
        .st-key-auth-page [data-testid="stTabs"] [data-baseweb="tab-list"] {
            display: grid;
            grid-template-columns: 1fr 1fr;
            width: 100%;
            background: #F4F6F2;
            border-radius: 11px;
            padding: 4px;
            gap: 4px;
        }
        .st-key-auth-page [data-testid="stTabs"] button[role="tab"] {
            justify-content: center;
            border-radius: 8px;
            min-height: 2.45rem;
            padding: .45rem .6rem;
        }
        .st-key-auth-page [data-testid="stTabs"] button[aria-selected="true"] {
            background: #fff;
            box-shadow: 0 1px 4px rgba(25, 40, 30, .09);
        }
        .st-key-auth-page [data-testid="stTextInput"] input {
            min-height: 2.75rem;
            border-radius: 9px;
        }
        .st-key-auth-page [data-testid="stForm"] {
            border: 0;
            padding: .9rem 0 0;
        }
        .st-key-auth-page [data-testid="stFormSubmitButton"] button {
            margin-top: .35rem;
            min-height: 2.8rem;
        }
        .st-key-auth-page [data-testid="stCaptionContainer"] {
            font-size: .74rem;
            line-height: 1.4;
        }
        .auth-footer {
            border-top: 1px solid #EEF0EB;
            color: #879188;
            text-align: center;
            font-size: .72rem;
            margin-top: 1.1rem;
            padding-top: .9rem;
        }

        /* Keep wide tables usable without forcing the entire page wider */
        [data-testid="stDataFrame"], [data-testid="stTable"] {
            max-width: 100%;
        }
        img, svg, video, canvas { max-width: 100%; }

        @media (max-width: 900px) {
            .block-container { padding-top: 1.2rem; }
            [data-testid="stMetric"] { padding: 13px 14px; }
        }
        @media (max-width: 700px) {
            .block-container { padding: .9rem .85rem 1.6rem; }
            .page-title { font-size: 1.55rem; }
            .page-subtitle { font-size: .86rem; margin-bottom: 1rem; }
            [data-testid="stHorizontalBlock"] {
                flex-wrap: wrap !important;
                gap: .7rem !important;
            }
            [data-testid="stHorizontalBlock"] > [data-testid="column"] {
                min-width: 100% !important;
                width: 100% !important;
                flex: 1 1 100% !important;
            }
            [data-testid="stMetric"] { padding: 12px 14px; }
            [data-testid="stMetricValue"] { font-size: 1.35rem; }
            [data-testid="stSidebar"] { min-width: 0; }
            .st-key-auth-page {
                width: 100%;
                margin: .35rem auto 1rem;
                padding: 1.15rem 1rem;
                border-radius: 16px;
                box-shadow: 0 10px 30px rgba(35, 51, 40, .06);
            }
            .auth-brand { margin-bottom: 1rem; }
            .auth-title { font-size: 1.55rem; }
            .auth-description { font-size: .84rem; margin-bottom: .9rem; }
            .st-key-auth-page [data-testid="stForm"] { padding-top: .65rem; }
            .st-key-auth-page [data-testid="stTextInput"] { margin-bottom: .35rem; }
            [data-testid="stDataFrame"] { width: 100%; overflow-x: auto; }
        }
        @media (max-width: 380px) {
            .block-container { padding-left: .65rem; padding-right: .65rem; }
            .st-key-auth-page { padding: 1rem .8rem; }
            .auth-title { font-size: 1.4rem; }
            .st-key-auth-page [data-testid="stTabs"] button[role="tab"] {
                font-size: .82rem;
                padding-left: .3rem;
                padding-right: .3rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
