from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.express as px
import streamlit as st

from stokivo.services.supabase_client import get_supabase
from stokivo.ui.components import page_heading


def render(settings, business) -> None:
    page_heading("Business overview", "Live performance from your selected business and branch.")
    client = get_supabase(settings)
    business_id = business["id"]
    branch_id = business["selected_branch"]["id"]
    timezone_name = business.get("timezone") or "Asia/Karachi"
    today = datetime.now(ZoneInfo(timezone_name)).date()
    start_today = datetime.combine(today, time.min, ZoneInfo(timezone_name)).isoformat()
    start_tomorrow = datetime.combine(today + timedelta(days=1), time.min, ZoneInfo(timezone_name)).isoformat()
    week_start = today - timedelta(days=6)
    week_start_iso = datetime.combine(week_start, time.min, ZoneInfo(timezone_name)).isoformat()

    sales_today = client.table("sales").select("id,total,subtotal,discount,tax,created_at") \
        .eq("business_id", business_id).eq("branch_id", branch_id) \
        .eq("status", "completed").gte("created_at", start_today) \
        .lt("created_at", start_tomorrow).execute().data or []
    recent_sales = client.table("sales").select("id,receipt_number,total,payment_method,created_at") \
        .eq("business_id", business_id).eq("branch_id", branch_id) \
        .order("created_at", desc=True).limit(8).execute().data or []
    products = client.table("products").select("id,name,sku,cost_price,selling_price,reorder_level") \
        .eq("business_id", business_id).eq("is_active", True).execute().data or []
    stock = client.table("inventory").select("product_id,quantity") \
        .eq("business_id", business_id).eq("branch_id", branch_id).execute().data or []
    expenses_today = client.table("expenses").select("amount") \
        .eq("business_id", business_id).eq("branch_id", branch_id) \
        .eq("expense_date", today.isoformat()).execute().data or []

    today_revenue = sum(float(row["total"]) for row in sales_today)
    today_expenses = sum(float(row["amount"]) for row in expenses_today)
    stock_by_id = {row["product_id"]: float(row["quantity"]) for row in stock}
    product_by_id = {row["id"]: row for row in products}
    low_stock = [
        {**product_by_id[product_id], "quantity": quantity}
        for product_id, quantity in stock_by_id.items()
        if product_id in product_by_id
        and quantity <= float(product_by_id[product_id]["reorder_level"])
    ]
    stock_cost_value = sum(
        stock_by_id.get(product["id"], 0) * float(product["cost_price"])
        for product in products
    )

    a, b, c, d = st.columns(4)
    a.metric("Sales today", _money(today_revenue, business))
    b.metric("Orders today", len(sales_today))
    c.metric("Expenses today", _money(today_expenses, business))
    d.metric("Inventory cost value", _money(stock_cost_value, business))

    st.markdown("#### Sales trend · last 7 days")
    sales_rows = client.table("sales").select("total,created_at") \
        .eq("business_id", business_id).eq("branch_id", branch_id) \
        .eq("status", "completed").gte("created_at", week_start_iso) \
        .lt("created_at", start_tomorrow).order("created_at").execute().data or []
    days = pd.date_range(week_start, today, freq="D")
    trend = pd.DataFrame({"date": days, "revenue": 0.0})
    for sale in sales_rows:
        local_date = pd.Timestamp(sale["created_at"]).tz_convert(timezone_name).date()
        trend.loc[trend.date.dt.date == local_date, "revenue"] += float(sale["total"])
    fig = px.area(trend, x="date", y="revenue", markers=True)
    fig.update_traces(line_color="#315C4C", fillcolor="rgba(49,92,76,.10)")
    fig.update_layout(height=280, margin=dict(l=0, r=8, t=12, b=0),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False, xaxis_title=None, yaxis_title=None)
    fig.update_yaxes(showgrid=True, gridcolor="#EDF0EA", tickprefix=f"{business.get('currency_code','PKR')} ")
    fig.update_xaxes(showgrid=False)
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### Stock to look at")
        if not low_stock:
            st.success("No low-stock products for this branch.")
        else:
            for product in sorted(low_stock, key=lambda row: row["quantity"])[:6]:
                st.markdown(
                    f'<div class="surface" style="padding:12px 14px;margin-bottom:8px"><b>{product["name"]}</b><div style="color:#8A7555;font-size:.8rem;margin-top:4px">{product["quantity"]:g} left · reorder at {product["reorder_level"]:g}</div></div>',
                    unsafe_allow_html=True,
                )
    with right:
        st.markdown("#### Recent sales")
        st.dataframe(recent_sales, hide_index=True, use_container_width=True)


def _money(value: float, business: dict) -> str:
    return f"{business.get('currency_code', 'PKR')} {value:,.2f}"
