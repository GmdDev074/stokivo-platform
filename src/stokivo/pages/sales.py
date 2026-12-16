import streamlit as st
from stokivo.data.demo import products,recent_sales
from stokivo.ui.components import page_heading

def render(settings) -> None:
    page_heading("Point of sale","A straightforward checkout for a busy counter.")
    st.info("Checkout is a preview only. No sale is recorded and no stock is changed.")
    catalog = products()
    left,right = st.columns([1.35,1],gap="large")
    with left:
        st.markdown("#### Product catalogue")
        st.dataframe(catalog[["sku","name","price","stock"]],hide_index=True,use_container_width=True)
    with right:
        st.markdown("#### New sale")
        st.text_input("Customer",placeholder="Walk-in customer")
        item = st.selectbox("Product",catalog.name.tolist())
        selected = catalog[catalog.name == item].iloc[0]
        quantity = st.number_input("Quantity",min_value=1,max_value=max(1,int(selected.stock)),value=1)
        st.metric("Line total",f"Rs {selected.price * quantity:,.0f}")
        st.button("Complete sale",type="primary",use_container_width=True,disabled=True,help="Transactional checkout is not enabled yet.")
    st.markdown("#### Recent sales")
    st.dataframe(recent_sales(),hide_index=True,use_container_width=True)
