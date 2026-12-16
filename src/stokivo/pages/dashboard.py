import plotly.express as px
import streamlit as st
from stokivo.data.demo import products, recent_sales, weekly_sales
from stokivo.ui.components import page_heading

def render(settings) -> None:
    page_heading("Good afternoon.", "Here is what is happening with your business today.")
    st.markdown('<div class="demo-note">Sample workspace · These figures are illustrative, not live business records.</div>', unsafe_allow_html=True)
    a,b,c,d = st.columns(4)
    a.metric("Today's sales","Rs 28,600","+8.4% vs last Sunday")
    b.metric("Gross profit","Rs 6,920","24.2% margin")
    c.metric("Orders today","29","4 more than yesterday")
    frame = products()
    d.metric("Low-stock items",str(int((frame.stock <= frame.reorder).sum())),"Need a restock")
    left,right = st.columns([1.65,1],gap="large")
    with left:
        st.markdown("#### Sales this week")
        fig = px.area(weekly_sales(),x="day",y="revenue",markers=True)
        fig.update_traces(line_color="#315C4C",fillcolor="rgba(49,92,76,.10)",hovertemplate="Rs %{y:,.0f}<extra></extra>")
        fig.update_layout(height=280,margin=dict(l=0,r=8,t=12,b=0),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",showlegend=False,xaxis_title=None,yaxis_title=None)
        fig.update_yaxes(showgrid=True,gridcolor="#EDF0EA",tickprefix="Rs ",zeroline=False)
        fig.update_xaxes(showgrid=False)
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
    with right:
        st.markdown("#### Stock to look at")
        low = frame[frame.stock <= frame.reorder].sort_values("stock")
        for row in low.head(4).itertuples():
            st.markdown(f'<div class="surface" style="padding:12px 14px;margin-bottom:8px"><b>{row.name}</b><div style="color:#8A7555;font-size:.8rem;margin-top:4px">{row.stock} left · reorder at {row.reorder}</div></div>',unsafe_allow_html=True)
    st.markdown("#### Recent transactions")
    st.dataframe(recent_sales(),hide_index=True,use_container_width=True,column_config={"total":st.column_config.NumberColumn("Total",format="Rs %d")})
