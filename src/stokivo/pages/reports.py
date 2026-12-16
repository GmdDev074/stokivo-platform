import io
import pandas as pd
import plotly.express as px
import streamlit as st
from stokivo.data.demo import products,weekly_sales
from stokivo.ui.components import page_heading

def render(settings) -> None:
    page_heading("Reports","A useful picture of sales, stock value and product movement.")
    st.markdown('<div class="demo-note">Report figures are illustrative sample data, not live business records.</div>',unsafe_allow_html=True)
    st.selectbox("Reporting period",["Last 7 days","Last 30 days","This month"])
    data,frame = weekly_sales(),products()
    left,right = st.columns(2)
    with left:
        st.markdown("#### Revenue by day")
        fig = px.bar(data,x="day",y="revenue")
        fig.update_traces(marker_color="#547966")
        fig.update_layout(height=300,margin=dict(l=0,r=0,t=10,b=0),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",xaxis_title=None,yaxis_title=None)
        st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
    with right:
        st.markdown("#### Inventory value")
        frame["stock_value"] = frame.stock * frame.cost
        st.metric("Cost value on hand",f"Rs {frame.stock_value.sum():,.0f}")
        st.metric("Potential retail value",f"Rs {(frame.stock * frame.price).sum():,.0f}")
        st.metric("Estimated margin on stock",f"Rs {((frame.price-frame.cost)*frame.stock).sum():,.0f}")
    output = io.BytesIO()
    with pd.ExcelWriter(output,engine="openpyxl") as writer:
        data.to_excel(writer,index=False,sheet_name="Sales")
        frame.to_excel(writer,index=False,sheet_name="Inventory")
    st.download_button("Download sample report (Excel)",output.getvalue(),"stokivo-sample-report.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
