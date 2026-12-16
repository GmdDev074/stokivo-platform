import pandas as pd
import streamlit as st
from stokivo.config import Settings
from stokivo.data.demo import products as demo_products
from stokivo.services.supabase_client import get_supabase

def list_products(settings: Settings) -> tuple[pd.DataFrame, bool]:
    """Load products for the active business; use sample data without a tenant."""
    client = get_supabase(settings)
    business_id = st.session_state.get("active_business_id")
    if client is None or not business_id:
        return demo_products(), True
    response = (client.table("products")
        .select("sku,name,category,stock_quantity,reorder_level,cost_price,selling_price")
        .eq("business_id", business_id).eq("is_active", True).order("name").execute())
    frame = pd.DataFrame(response.data or [])
    if frame.empty:
        return pd.DataFrame(columns=["sku","name","category","stock","reorder","cost","price"]), False
    return frame.rename(columns={"stock_quantity":"stock","reorder_level":"reorder","cost_price":"cost","selling_price":"price"}), False
