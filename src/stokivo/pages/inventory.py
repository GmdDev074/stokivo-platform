import streamlit as st

from stokivo.repositories.inventory import adjust_stock, create_product, list_categories, list_products
from stokivo.services.supabase_client import get_supabase
from stokivo.ui.components import page_heading


def render(settings, business) -> None:
    page_heading("Inventory", "Manage products, stock levels and replenishment.")
    client = get_supabase(settings)
    business_id = business["id"]
    branch_id = business["selected_branch"]["id"]
    role = business["role"]
    frame = list_products(settings, business_id, branch_id)

    search, category, action = st.columns([2.1, 1, 1], gap="medium", vertical_alignment="bottom")
    with search:
        query = st.text_input("Search products", placeholder="Search by name or SKU")
    with category:
        categories = ["All categories"] + sorted(frame.category.dropna().unique().tolist())
        selected_category = st.selectbox("Category", categories)
    with action:
        if role in ("owner", "manager"):
            with st.popover("＋ Add product", use_container_width=True):
                _create_product_form(client, business_id, branch_id)
        else:
            st.button("＋ Add product", use_container_width=True, disabled=True,
                      help="Only owners and managers can add products.")

    filtered = frame.copy()
    if query:
        filtered = filtered[
            filtered.name.str.contains(query, case=False, na=False)
            | filtered.sku.str.contains(query, case=False, na=False)
        ]
    if selected_category != "All categories":
        filtered = filtered[filtered.category == selected_category]
    if not filtered.empty:
        filtered["Stock status"] = filtered.apply(
            lambda row: "Restock" if row.stock <= row.reorder else "In stock", axis=1
        )

    st.dataframe(
        filtered.drop(columns=["id"], errors="ignore"),
        hide_index=True,
        use_container_width=True,
        column_config={
            "cost": st.column_config.NumberColumn("Cost price", format="%.2f"),
            "price": st.column_config.NumberColumn("Selling price", format="%.2f"),
            "stock": st.column_config.NumberColumn("On hand", format="%.3f"),
            "reorder": st.column_config.NumberColumn("Reorder at", format="%.3f"),
        },
    )
    st.caption(f"Showing {len(filtered)} of {len(frame)} products in this branch.")

    if role not in ("owner", "manager"):
        st.info("Stock adjustments are restricted to business owners and managers.")
        return

    st.markdown("#### Adjust stock")
    if frame.empty:
        st.info("Add a product before recording a stock adjustment.")
        return

    product_lookup = {row.id: f"{row.name} · {row.sku}" for row in frame.itertuples()}
    with st.form("inventory_stock_adjustment"):
        product_id = st.selectbox("Product", list(product_lookup), format_func=lambda value: product_lookup[value])
        current_stock = float(frame.loc[frame.id == product_id, "stock"].iloc[0])
        st.caption(f"Current stock: {current_stock:g}")
        delta = st.number_input("Quantity change (negative removes stock)", value=0.0, step=1.0, format="%.3f")
        note = st.text_input("Reason / note", placeholder="Stock count correction")
        submitted = st.form_submit_button("Save stock adjustment", type="primary")
    if submitted:
        if delta == 0:
            st.error("Enter a non-zero quantity change.")
        else:
            try:
                with st.spinner("Updating stock..."):
                    adjust_stock(client, business_id, branch_id, product_id, delta, note)
                st.success("Stock updated and movement recorded.")
                st.rerun()
            except Exception as exc:
                st.error(_safe_error(exc))


def _create_product_form(client, business_id: str, branch_id: str) -> None:
    st.markdown("#### New product")
    categories = list_categories(client, business_id)
    with st.form("inventory_create_product"):
        name = st.text_input("Product name")
        sku = st.text_input("SKU")
        category_options = {"Uncategorised": None}
        category_options.update({row["name"]: row["id"] for row in categories})
        category_name = st.selectbox("Category", list(category_options))
        cost = st.number_input("Cost price", min_value=0.0, step=10.0)
        price = st.number_input("Selling price", min_value=0.0, step=10.0)
        reorder = st.number_input("Reorder level", min_value=0.0, step=1.0)
        opening = st.number_input("Opening stock", min_value=0.0, step=1.0)
        submitted = st.form_submit_button("Create product", type="primary", use_container_width=True)
    if submitted:
        if not name.strip() or not sku.strip():
            st.error("Product name and SKU are required.")
        else:
            try:
                with st.spinner("Saving product..."):
                    create_product(client, business_id, branch_id, sku=sku, name=name,
                        category_id=category_options[category_name], cost_price=cost,
                        selling_price=price, reorder_level=reorder, opening_stock=opening)
                st.success("Product created.")
                st.rerun()
            except Exception as exc:
                st.error(_safe_error(exc))


def _safe_error(exc: Exception) -> str:
    return str(exc).splitlines()[0][:240] or "The operation could not be completed."
