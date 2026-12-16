from datetime import datetime
from zoneinfo import ZoneInfo, available_timezones

import streamlit as st
from babel.core import get_global
from babel.numbers import get_currency_name, get_currency_symbol, get_territory_currencies

from stokivo.repositories.workspaces import create_workspace, list_user_workspaces


def _currencies() -> dict[str, str]:
    codes: set[str] = set()
    for territory in get_global("territory_currencies"):
        codes.update(get_territory_currencies(territory, tender=True))
    return {
        code: f"{code} — {get_currency_name(code, locale='en')} ({get_currency_symbol(code, locale='en')})"
        for code in sorted(codes)
    }


def _timezones() -> list[str]:
    return sorted(available_timezones())


def render_workspace_gate(client, user) -> dict | None:
    user_id = str(user.id)
    try:
        workspaces = list_user_workspaces(client, user_id)
    except Exception as exc:
        st.error("Could not load your business workspaces. Please refresh and try again.")
        st.caption(str(exc).splitlines()[0][:240])
        return None

    if not workspaces:
        st.markdown("## Set up your business")
        st.write("Create your first workspace. Your products, stock, sales and reports will belong to this business.")
        currencies = _currencies()
        currency_codes = list(currencies)
        with st.form("create_first_workspace"):
            name = st.text_input("Business name", placeholder="e.g. Green Basket Market")
            currency = st.selectbox(
                "Business currency",
                currency_codes,
                index=currency_codes.index("PKR") if "PKR" in currency_codes else 0,
                format_func=lambda code: currencies[code],
            )
            timezone_names = _timezones()
            timezone_name = st.selectbox(
                "Business timezone",
                timezone_names,
                index=timezone_names.index("Asia/Karachi") if "Asia/Karachi" in timezone_names else 0,
            )
            submitted = st.form_submit_button(
                "Create business workspace", type="primary", use_container_width=True
            )
        if submitted:
            if len(name.strip()) < 2:
                st.error("Enter a business name with at least 2 characters.")
            else:
                try:
                    with st.spinner("Setting up your workspace..."):
                        create_workspace(client, name, currency, timezone_name)
                    st.success("Your business workspace has been created.")
                    st.rerun()
                except Exception as exc:
                    st.error("Workspace setup failed. Please try again.")
                    st.caption(str(exc).splitlines()[0][:240])
        return None

    business_ids = [row["id"] for row in workspaces]
    active_business_id = st.session_state.get("active_business_id")
    if active_business_id not in business_ids:
        active_business_id = business_ids[0]
        st.session_state["active_business_id"] = active_business_id

    business_by_id = {row["id"]: row for row in workspaces}
    business_labels = {
        row["id"]: f"{row['name']} · {row['role'].title()}" for row in workspaces
    }
    selected_business_id = st.selectbox(
        "Business workspace",
        business_ids,
        index=business_ids.index(active_business_id),
        format_func=lambda value: business_labels[value],
        key="workspace_business_selector",
    )
    if selected_business_id != st.session_state.get("active_business_id"):
        st.session_state["active_business_id"] = selected_business_id
        st.session_state.pop("active_branch_id", None)
    business = business_by_id[selected_business_id]

    branches = business["branches"]
    if not branches:
        st.warning("This workspace does not have an active branch yet.")
        if business["role"] in ("owner", "manager"):
            with st.form("create_first_branch"):
                branch_name = st.text_input("Branch name", value="Main branch")
                submitted = st.form_submit_button("Create branch", type="primary")
            if submitted:
                try:
                    client.table("branches").insert(
                        {"business_id": selected_business_id, "name": branch_name.strip()}
                    ).execute()
                    st.rerun()
                except Exception as exc:
                    st.error("Could not create the branch.")
                    st.caption(str(exc).splitlines()[0][:240])
        else:
            st.info("Ask a business owner or manager to create a branch.")
        return None

    branch_ids = [row["id"] for row in branches]
    active_branch_id = st.session_state.get("active_branch_id")
    if active_branch_id not in branch_ids:
        active_branch_id = branch_ids[0]
        st.session_state["active_branch_id"] = active_branch_id

    branch_by_id = {row["id"]: row for row in branches}
    branch_labels = {row["id"]: row["name"] for row in branches}
    selected_branch_id = st.selectbox(
        "Branch",
        branch_ids,
        index=branch_ids.index(active_branch_id),
        format_func=lambda value: branch_labels[value],
        key="workspace_branch_selector",
    )
    st.session_state["active_branch_id"] = selected_branch_id
    business["selected_branch"] = branch_by_id[selected_branch_id]
    return business
