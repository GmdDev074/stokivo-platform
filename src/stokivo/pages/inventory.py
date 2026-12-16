import streamlit as st
from stokivo.repositories.inventory import list_products
from stokivo.ui.components import page_heading

def render(settings) -> None:
    page_heading("Inventory","Know what is on the shelf and what needs ordering.")
    frame,demo = list_products(settings)
    if demo:
        st.markdown('<div class="demo-note">Sample inventory is shown. Connect Supabase and complete sign-in to load your products.</div>',unsafe_allow_html=True)
    search,category,action = st.columns([2,1,1])
    with search:
        query = st.text_input("Search products",placeholder="Search by name or SKU")
    with category:
        categories = ["All categories"] + sorted(frame.category.dropna().unique().tolist()) if not frame.empty else ["All categories"]
        selected = st.selectbox("Category",categories)
    with action:
        st.write("")
        st.write("")
        st.button("＋ Add product",type="primary",use_container_width=True,disabled=True,help="Product creation is not enabled in this preview.")
    filtered = frame.copy()
    if query:
        filtered = filtered[filtered.name.str.contains(query,case=False,na=False) | filtered.sku.str.contains(query,case=False,na=False)]
    if selected != "All categories":
        filtered = filtered[filtered.category == selected]
    if not filtered.empty:
        filtered["Stock status"] = filtered.apply(lambda r:"Restock" if r.stock <= r.reorder else "In stock",axis=1)
    st.dataframe(filtered,hide_index=True,use_container_width=True,column_config={
        "cost":st.column_config.NumberColumn("Cost price",format="Rs %,.0f"),
        "price":st.column_config.NumberColumn("Selling price",format="Rs %,.0f"),
        "stock":st.column_config.NumberColumn("On hand",format="%d"),
        "reorder":st.column_config.NumberColumn("Reorder at",format="%d"),
    })
    st.caption(f"Showing {len(filtered)} of {len(frame)} products.")
