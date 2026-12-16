from __future__ import annotations

import json
from datetime import date

import pandas as pd
import streamlit as st

from stokivo.ui.components import page_heading


def _rpc(client, name: str, params: dict | None = None):
    response = client.rpc(name, params or {}).execute()
    return response.data


def _records(value):
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        return [value]
    return []


def _money_by_currency(rows, amount_key: str, currency_key: str = "currency"):
    if not rows:
        st.caption("No recorded transactions yet.")
        return
    frame = pd.DataFrame(rows)
    if currency_key in frame and amount_key in frame:
        frame = frame.rename(columns={currency_key: "Currency", amount_key: "Amount"})
        st.dataframe(frame, hide_index=True, use_container_width=True)
    else:
        st.json(rows)


def _download_csv(rows, filename: str, label: str):
    if rows:
        data = pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig")
        st.download_button(label, data, filename, "text/csv", use_container_width=False)


def _overview(client):
    st.subheader("Platform overview")
    data = _rpc(client, "platform_admin_overview")
    if not isinstance(data, dict):
        st.error("Platform analytics returned an unexpected response.")
        return

    metrics = [
        ("Organizations", data.get("organizations", 0)),
        ("Registered users", data.get("users", 0)),
        ("Branches", data.get("branches", 0)),
        ("Products", data.get("products", 0)),
        ("Sales transactions", data.get("sales_count", 0)),
        ("Expense records", data.get("expenses_count", 0)),
    ]
    rows = st.columns(3)
    for index, (label, value) in enumerate(metrics):
        with rows[index % 3]:
            st.metric(label, f"{int(value or 0):,}")

    st.divider()
    left, right = st.columns(2)
    with left:
        st.markdown("#### Growth")
        st.metric("Organizations created in last 30 days", int(data.get("organizations_30d", 0) or 0))
        st.metric("Users registered in last 30 days", int(data.get("users_30d", 0) or 0))
        monthly = data.get("monthly_organizations") or []
        if monthly:
            growth = pd.DataFrame(monthly)
            if {"month", "count"}.issubset(growth.columns):
                growth["month"] = pd.to_datetime(growth["month"])
                growth = growth.set_index("month")
                st.bar_chart(growth["count"], use_container_width=True)
        else:
            st.caption("Organization registration history will appear here.")
    with right:
        st.markdown("#### Financial activity by organization currency")
        st.caption("Amounts in different currencies are intentionally not combined.")
        st.markdown("**Sales revenue**")
        _money_by_currency(data.get("sales_by_currency") or [], "revenue")
        st.markdown("**Recorded expenses**")
        _money_by_currency(data.get("expenses_by_currency") or [], "amount")

    st.divider()
    st.markdown("#### Recently created organizations")
    recent = data.get("recent_organizations") or []
    if recent:
        st.dataframe(pd.DataFrame(recent), hide_index=True, use_container_width=True)
    else:
        st.info("No organizations have been created yet.")


def _organizations(client):
    st.subheader("Organizations")
    search = st.text_input("Search organizations", placeholder="Business name or organization ID",
                           key="platform_org_search")
    records = _records(_rpc(client, "platform_admin_organizations", {"p_search": search or None}))
    if records:
        frame = pd.DataFrame(records)
        st.caption(f"{len(frame):,} organizations")
        st.dataframe(frame, hide_index=True, use_container_width=True)
        _download_csv(records, "stokivo-organizations.csv", "Export organizations")
        choices = {f"{row['name']} · {str(row['id'])[:8]}": row["id"] for row in records}
        selected_label = st.selectbox("Inspect organization", list(choices), key="platform_org_detail_choice")
        if selected_label:
            detail = _rpc(client, "platform_admin_organization_detail",
                           {"p_business_id": choices[selected_label]})
            _organization_detail(detail)
    else:
        st.info("No matching organizations found.")


def _organization_detail(detail):
    if not isinstance(detail, dict):
        st.error("Could not load organization details.")
        return
    organization = detail.get("organization") or {}
    stats = detail.get("stats") or {}
    st.markdown(f"### {organization.get('name', 'Organization details')}")
    st.caption(f"ID: {organization.get('id', '—')} · Created: {organization.get('created_at', '—')}")
    st.caption(f"Currency: {organization.get('currency_code', '—')} · Timezone: {organization.get('timezone', '—')}")
    cols = st.columns(4)
    for col, label, key in zip(
        cols, ("Members", "Branches", "Products", "Completed sales"),
        ("active_members", "branches", "products", "sales_count")
    ):
        col.metric(label, f"{int(stats.get(key, 0) or 0):,}")
    st.caption(
        f"Sales total: {stats.get('sales_total', 0)} {organization.get('currency_code', '')} · "
        f"Recorded expenses: {stats.get('expenses_total', 0)} {organization.get('currency_code', '')}"
    )

    tabs = st.tabs(["Members", "Branches", "Products", "Sales", "Expenses", "Stock movements", "Audit log"])
    keys = ["members", "branches", "products", "sales", "expenses", "stock_movements", "audit_logs"]
    for tab, key in zip(tabs, keys):
        with tab:
            rows = detail.get(key) or []
            if rows:
                st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
                _download_csv(rows, f"organization-{key}.csv", f"Export {key.replace('_', ' ')}")
            else:
                st.info("No records available in this section.")


def _users(client):
    st.subheader("Users")
    search = st.text_input("Search users", placeholder="Name, email or user ID", key="platform_user_search")
    records = _records(_rpc(client, "platform_admin_users", {"p_search": search or None}))
    if records:
        st.dataframe(pd.DataFrame(records), hide_index=True, use_container_width=True)
        _download_csv(records, "stokivo-users.csv", "Export users")
    else:
        st.info("No matching users found.")


def _activity(client):
    st.subheader("Platform activity")
    rows = _records(_rpc(client, "platform_admin_activity", {"p_limit": 250}))
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        _download_csv(rows, "stokivo-platform-activity.csv", "Export activity")
    else:
        st.info("No audit events have been recorded yet.")


def render(client, user) -> None:
    page_heading("Platform administration", "Read-only visibility across Stokivo organizations, users and business activity.")
    st.info("Platform-wide access is enabled for this account. Data shown here is read-only.")
    try:
        tabs = st.tabs(["Overview", "Organizations", "Users", "Activity"])
        with tabs[0]:
            _overview(client)
        with tabs[1]:
            _organizations(client)
        with tabs[2]:
            _users(client)
        with tabs[3]:
            _activity(client)
    except Exception as exc:
        st.error("Platform analytics could not be loaded.")
        st.caption(str(exc).splitlines()[0][:240])
