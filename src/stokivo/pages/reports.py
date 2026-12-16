import io
from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from stokivo.services.supabase_client import get_supabase
from stokivo.ui.components import page_heading


def render(settings, business) -> None:
    page_heading("Reports", "Review real sales, expenses and stock value for your business.")
    client = get_supabase(settings)
    business_id = business["id"]
    branch_id = business["selected_branch"]["id"]

    period = st.selectbox("Reporting period", ["Last 7 days", "Last 30 days", "This month", "This year"])
    today = date.today()
    if period == "Last 7 days":
        start = today - timedelta(days=6)
    elif period == "Last 30 days":
        start = today - timedelta(days=29)
    elif period == "This month":
        start = today.replace(day=1)
    else:
        start = today.replace(month=1, day=1)

    sales = client.table("sales").select(
        "id,receipt_number,subtotal,discount,tax,total,payment_method,status,created_at"
    ).eq("business_id", business_id).eq("branch_id", branch_id) \
      .gte("created_at", start.isoformat()).lt("created_at", (today + timedelta(days=1)).isoformat()) \
      .order("created_at", desc=True).execute().data or []
    expenses = client.table("expenses").select(
        "id,category,description,amount,expense_date"
    ).eq("business_id", business_id).eq("branch_id", branch_id) \
      .gte("expense_date", start.isoformat()).lte("expense_date", today.isoformat()) \
      .order("expense_date", desc=True).execute().data or []
    products = client.table("products").select(
        "id,name,sku,cost_price,selling_price,reorder_level"
    ).eq("business_id", business_id).eq("is_active", True).execute().data or []
    stock = client.table("inventory").select("product_id,quantity") \
        .eq("business_id", business_id).eq("branch_id", branch_id).execute().data or []

    currency = business.get("currency_code", "PKR")
    revenue = sum(float(row["total"]) for row in sales if row["status"] == "completed")
    expense_total = sum(float(row["amount"]) for row in expenses)
    stock_by_id = {row["product_id"]: float(row["quantity"]) for row in stock}
    cost_value = sum(stock_by_id.get(row["id"], 0) * float(row["cost_price"]) for row in products)
    retail_value = sum(stock_by_id.get(row["id"], 0) * float(row["selling_price"]) for row in products)

    a, b, c, d = st.columns(4)
    a.metric("Revenue", f"{currency} {revenue:,.2f}")
    b.metric("Expenses", f"{currency} {expense_total:,.2f}")
    c.metric("Stock at cost", f"{currency} {cost_value:,.2f}")
    d.metric("Orders", sum(1 for row in sales if row["status"] == "completed"))

    st.markdown("#### Revenue by day")
    if sales:
        trend = pd.DataFrame(sales)
        trend["date"] = pd.to_datetime(trend.created_at).dt.date
        daily = trend[trend.status == "completed"].groupby("date", as_index=False).total.sum()
        fig = px.bar(daily, x="date", y="total")
        fig.update_traces(marker_color="#547966")
        fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            xaxis_title=None, yaxis_title=None)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    else:
        st.info("No sales were recorded during this reporting period.")

    st.markdown("#### Sales transactions")
    st.dataframe(sales, hide_index=True, use_container_width=True)
    st.markdown("#### Expenses")
    st.dataframe(expenses, hide_index=True, use_container_width=True)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        pd.DataFrame(sales).to_excel(writer, index=False, sheet_name="Sales")
        pd.DataFrame(expenses).to_excel(writer, index=False, sheet_name="Expenses")
        pd.DataFrame(products).to_excel(writer, index=False, sheet_name="Products")
        pd.DataFrame(stock).to_excel(writer, index=False, sheet_name="Inventory")
    st.download_button("Download live report (Excel)", output.getvalue(),
        "stokivo-business-report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
