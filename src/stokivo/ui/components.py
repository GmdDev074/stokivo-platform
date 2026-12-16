import streamlit as st

def page_heading(title: str, subtitle: str) -> None:
    st.markdown(f'<div class="eyebrow">STOKIVO WORKSPACE</div><div class="page-title">{title}</div><p class="page-subtitle">{subtitle}</p>', unsafe_allow_html=True)

def render_sidebar(pages: dict, demo_mode: bool) -> str:
    with st.sidebar:
        st.markdown('<div style="padding:12px 4px 24px"><div style="font:800 1.55rem Manrope,sans-serif;letter-spacing:-.06em;color:#263D32">stokivo<span style="color:#9AAB9E">.</span></div><div style="font-size:.72rem;color:#78847B">A clearer way to run your shop</div></div>', unsafe_allow_html=True)
        st.caption("WORKSPACE")
        selected = st.radio("Navigation", list(pages), format_func=lambda key: f"{pages[key][0]}   {key}", label_visibility="collapsed")
        st.divider()
        st.caption("CURRENT BUSINESS")
        st.markdown("**Green Basket Market**")
        st.caption("Main branch · Lahore")
        st.divider()
        st.caption("Demo workspace" if demo_mode else "Cloud configured")
        st.caption("v0.1 · Early access")
    return selected

def render_topbar(page: str) -> None:
    left, right = st.columns([5, 1])
    with left:
        st.caption(f"STOKIVO  /  {page.upper()}")
    with right:
        st.markdown("<div style='text-align:right;color:#6F7B72;font-size:.82rem'>Owner preview</div>", unsafe_allow_html=True)
