import uuid

import streamlit as st

from stokivo.repositories.inventory import list_products
from stokivo.services.supabase_client import get_supabase
from stokivo.ui.components import page_heading


def render(settings, business) -> None:
    page_heading("Point of sale", "Build a basket and complete a real, stock-aware checkout.")
    client = get_supabase(settings)
    business_id = business["id"]
    branch_id = business["selected_branch"]["id"]
    role = business["role"]
    catalog = list_products(settings, business_id, branch_id)

    if catalog.empty:
        st.info("Add products and opening stock in Inventory before making a sale.")
        return
    if "pos_cart" not in st.session_state:
        st.session_state["pos_cart"] = {}

    left, right = st.columns([1.2, 1], gap="large")
    with left:
        st.markdown("#### Product catalogue")
        query = st.text_input("Find a product", placeholder="Product name or SKU")
        visible = catalog
        if query:
            visible = catalog[
                catalog.name.str.contains(query, case=False, na=False)
                | catalog.sku.str.contains(query, case=False, na=False)
            ]
        st.dataframe(visible[["sku", "name", "price", "stock"]], hide_index=True, use_container_width=True)
        product_ids = visible.id.tolist()
        if product_ids:
            labels = {row.id: f"{row.name} · {row.sku} · stock {row.stock:g}" for row in visible.itertuples()}
            with st.form("pos_add_item"):
                product_id = st.selectbox("Add to basket", product_ids, format_func=lambda value: labels[value])
                max_qty = max(0.001, float(catalog.loc[catalog.id == product_id, "stock"].iloc[0]))
                quantity = st.number_input("Quantity", min_value=0.001, max_value=max_qty,
                    value=min(1.0, max_qty), step=1.0, format="%.3f")
                add = st.form_submit_button("Add item", type="primary")
            if add:
                cart = st.session_state["pos_cart"]
                cart[product_id] = cart.get(product_id, 0.0) + quantity
                st.session_state["pos_cart"] = cart
                st.rerun()

    with right:
        st.markdown("#### Current basket")
        cart = st.session_state["pos_cart"]
        cart_rows = []
        for product_id, quantity in list(cart.items()):
            match = catalog[catalog.id == product_id]
            if match.empty:
                cart.pop(product_id, None)
                continue
            product = match.iloc[0]
            cart_rows.append({"id": product_id, "Product": product["name"],
                "Quantity": quantity, "Price": product["price"],
                "Total": quantity * product["price"], "Available": product["stock"]})
        st.session_state["pos_cart"] = cart
        if not cart_rows:
            st.caption("Your basket is empty.")
        else:
            st.dataframe([{key: value for key, value in row.items() if key != "id"} for row in cart_rows],
                hide_index=True, use_container_width=True)
            remove_id = st.selectbox("Remove item", [row["id"] for row in cart_rows],
                format_func=lambda value: next(row["Product"] for row in cart_rows if row["id"] == value))
            if st.button("Remove selected item", use_container_width=True):
                cart.pop(remove_id, None)
                st.session_state["pos_cart"] = cart
                st.rerun()

            subtotal = sum(row["Total"] for row in cart_rows)
            if role in ("owner", "manager"):
                discount = st.number_input("Discount", min_value=0.0, max_value=float(subtotal), step=10.0)
                tax = st.number_input("Tax", min_value=0.0, step=10.0)
            else:
                discount = 0.0
                tax = 0.0
                st.caption("Cashier checkout uses the standard product prices. Discounts and tax overrides require a manager.")
            payment = st.selectbox("Payment method", ["cash", "card", "bank", "other"])
            st.metric("Total due", f"{subtotal - discount + tax:,.2f}")
            if st.button("Complete sale", type="primary", use_container_width=True):
                if any(row["Quantity"] > row["Available"] for row in cart_rows):
                    st.error("The basket contains quantities above current stock. Refresh and review it.")
                else:
                    try:
                        key = st.session_state.setdefault("pos_idempotency_key", str(uuid.uuid4()))
                        items = [{"product_id": row["id"], "quantity": row["Quantity"]} for row in cart_rows]
                        with st.spinner("Recording sale and updating stock..."):
                            response = client.rpc("complete_sale", {
                                "p_business_id": business_id, "p_branch_id": branch_id,
                                "p_items": items, "p_discount": discount, "p_tax": tax,
                                "p_payment_method": payment, "p_idempotency_key": key,
                            }).execute()
                        sale_id = response.data
                        st.session_state["pos_last_sale_id"] = sale_id
                        st.session_state["pos_cart"] = {}
                        st.session_state["pos_idempotency_key"] = str(uuid.uuid4())
                        st.success(f"Sale completed. Reference: {sale_id}")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc).splitlines()[0][:240])

    st.markdown("#### Recent sales")
    recent_query = client.table("sales").select("id,receipt_number,total,payment_method,created_at") \
        .eq("business_id", business_id).eq("branch_id", branch_id)
    if role == "cashier":
        recent_query = recent_query.eq("created_by", str(client.auth.get_user().user.id))
    recent = recent_query.order("created_at", desc=True).limit(10).execute().data or []
    st.dataframe(recent, hide_index=True, use_container_width=True)
