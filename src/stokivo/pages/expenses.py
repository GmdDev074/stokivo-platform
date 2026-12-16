from datetime import date

import pandas as pd
import streamlit as st

from stokivo.services.supabase_client import get_supabase
from stokivo.ui.components import page_heading


EXPENSE_CATEGORIES = ["Rent", "Utilities", "Transport", "Supplies", "Salaries", "Maintenance", "Marketing", "Other"]


def render(settings, business) -> None:
    page_heading("Expenses", "Record and review the operating costs of your business.")
    client = get_supabase(settings)
    business_id = business["id"]
    branch_id = business["selected_branch"]["id"]
    role = business["role"]

    if role in ("owner", "manager"):
        with st.expander("＋ Record an expense", expanded=False):
            with st.form("create_expense"):
                category = st.selectbox("Category", EXPENSE_CATEGORIES)
                description = st.text_input("Description", placeholder="e.g. Electricity bill")
                amount = st.number_input("Amount", min_value=0.01, step=100.0)
                expense_date = st.date_input("Expense date", value=date.today())
                submitted = st.form_submit_button("Save expense", type="primary")
            if submitted:
                if not description.strip():
                    st.error("Enter a description for this expense.")
                else:
                    try:
                        client.table("expenses").insert({
                            "business_id": business_id,
                            "branch_id": branch_id,
                            "category": category,
                            "description": description.strip(),
                            "amount": amount,
                            "expense_date": expense_date.isoformat(),
                            "created_by": str(client.auth.get_user().user.id),
                        }).execute()
                        st.success("Expense recorded.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc).splitlines()[0][:240])
    else:
        st.info("Expense records are available to business owners and managers.")

    expenses = client.table("expenses").select(
        "id,category,description,amount,expense_date,created_at"
    ).eq("business_id", business_id).eq("branch_id", branch_id) \
      .order("expense_date", desc=True).limit(500).execute().data or []
    frame = pd.DataFrame(expenses)
    if frame.empty:
        st.info("No expenses have been recorded for this branch yet.")
        return

    today = date.today()
    month_rows = frame[pd.to_datetime(frame.expense_date).dt.month == today.month]
    a, b, c = st.columns(3)
    a.metric("This month", f"{business.get('currency_code','PKR')} {month_rows.amount.sum():,.2f}")
    b.metric("Recorded entries", len(frame))
    top_category = month_rows.groupby("category").amount.sum().idxmax() if not month_rows.empty else "—"
    c.metric("Largest category", top_category)

    st.markdown("#### Expense history")
    st.dataframe(frame.drop(columns=["id", "created_at"], errors="ignore"),
        hide_index=True, use_container_width=True,
        column_config={"amount": st.column_config.NumberColumn("Amount", format="%.2f")})
