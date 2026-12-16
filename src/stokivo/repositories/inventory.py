import pandas as pd
import streamlit as st

from stokivo.config import Settings
from stokivo.data.demo import products as demo_products
from stokivo.services.supabase_client import get_supabase


def list_products(settings: Settings) -> tuple[pd.DataFrame, bool]:
    """Load stock for the selected branch; fall back to clearly labelled sample data."""
    client = get_supabase(settings)
    business_id = st.session_state.get("active_business_id")
    branch_id = st.session_state.get("active_branch_id")
    if client is None or not business_id or not branch_id:
        return demo_products(), True

    product_rows = (
        client.table("products")
        .select("id,sku,name,category_id,cost_price,selling_price,reorder_level")
        .eq("business_id", business_id)
        .eq("is_active", True)
        .order("name")
        .execute()
        .data
        or []
    )
    stock_rows = (
        client.table("inventory")
        .select("product_id,quantity")
        .eq("business_id", business_id)
        .eq("branch_id", branch_id)
        .execute()
        .data
        or []
    )
    categories = (
        client.table("categories")
        .select("id,name")
        .eq("business_id", business_id)
        .execute()
        .data
        or []
    )
    category_names = {row["id"]: row["name"] for row in categories}
    stock_by_product = {row["product_id"]: row["quantity"] for row in stock_rows}

    rows = []
    for product in product_rows:
        rows.append({
            "sku": product["sku"],
            "name": product["name"],
            "category": category_names.get(product.get("category_id"), "Uncategorised"),
            "stock": stock_by_product.get(product["id"], 0),
            "reorder": product["reorder_level"],
            "cost": product["cost_price"],
            "price": product["selling_price"],
        })
    return pd.DataFrame(rows, columns=["sku", "name", "category", "stock", "reorder", "cost", "price"]), False
