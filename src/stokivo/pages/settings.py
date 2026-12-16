import secrets
from datetime import datetime, timezone
from zoneinfo import ZoneInfo, available_timezones

import streamlit as st
from babel.core import get_global
from babel.numbers import get_currency_name, get_currency_symbol, get_territory_currencies

from stokivo.services.supabase_client import get_supabase
from stokivo.ui.components import page_heading


def _currency_options() -> dict[str, str]:
    codes: set[str] = set()
    for territory in get_global("territory_currencies"):
        codes.update(get_territory_currencies(territory, tender=True))
    return {
        code: f"{code} — {get_currency_name(code, locale='en')} ({get_currency_symbol(code, locale='en')})"
        for code in sorted(codes)
    }


def _timezone_options() -> dict[str, str]:
    options: dict[str, str] = {}
    now = datetime.now(timezone.utc)
    for zone_name in sorted(available_timezones()):
        try:
            local_time = now.astimezone(ZoneInfo(zone_name))
            offset = local_time.strftime("%z")
            formatted = f"UTC{offset[:3]}:{offset[3:]}" if offset else "UTC"
            options[zone_name] = f"{zone_name} ({formatted})"
        except (ValueError, KeyError):
            continue
    return options


def _show_error(exc: Exception) -> None:
    st.error(str(exc).splitlines()[0][:240] or "The operation could not be completed.")


def _render_branches(client, business: dict, role: str) -> None:
    business_id = business["id"]
    st.markdown("#### Branches")
    branches = client.table("branches").select("id,name,address,is_active").eq(
        "business_id", business_id
    ).eq("is_active", True).order("name").execute().data or []
    st.dataframe(
        [{"Branch": row["name"], "Address": row.get("address") or "—",
          "Status": "Active" if row["is_active"] else "Inactive"} for row in branches],
        hide_index=True, use_container_width=True,
    )
    if role != "owner":
        st.caption("Only the business owner can create or edit branches.")
        return

    with st.expander("＋ Add a branch", expanded=False):
        with st.form("create_business_branch"):
            name = st.text_input("Branch name", placeholder="e.g. Gulberg Branch")
            address = st.text_input("Address (optional)")
            submitted = st.form_submit_button("Create branch", type="primary")
        if submitted:
            if len(name.strip()) < 2:
                st.error("Branch name must contain at least 2 characters.")
            else:
                try:
                    client.table("branches").insert({
                        "business_id": business_id,
                        "name": name.strip(),
                        "address": address.strip() or None,
                    }).execute()
                    st.success("Branch created.")
                    st.rerun()
                except Exception as exc:
                    _show_error(exc)

    branch = business["selected_branch"]
    with st.expander("Edit selected branch", expanded=False):
        with st.form("save_branch_settings"):
            branch_name = st.text_input("Branch name", value=branch["name"])
            branch_address = st.text_input("Branch address", value=branch.get("address") or "")
            submitted = st.form_submit_button("Save branch details")
        if submitted:
            if len(branch_name.strip()) < 2:
                st.error("Branch name must contain at least 2 characters.")
            else:
                try:
                    client.table("branches").update({
                        "name": branch_name.strip(),
                        "address": branch_address.strip() or None,
                    }).eq("id", branch["id"]).eq("business_id", business_id).execute()
                    st.success("Branch details saved.")
                    st.rerun()
                except Exception as exc:
                    _show_error(exc)


def _render_employee_management(client, business: dict, role: str) -> None:
    st.markdown("#### Employees and permissions")
    business_id = business["id"]
    st.caption(
        "Invite employees by email. They create their own Stokivo sign-in, confirm their email "
        "if required, then enter the invitation code to join this business."
    )

    with st.expander("＋ Invite an employee", expanded=False):
        with st.form("invite_business_employee"):
            email = st.text_input("Employee email", placeholder="employee@example.com")
            role_options = ["cashier"] if role == "manager" else ["manager", "cashier"]
            invited_role = st.selectbox("Assign role", role_options)
            submitted = st.form_submit_button("Generate invitation", type="primary")
        if submitted:
            if "@" not in email or len(email.strip()) < 5:
                st.error("Enter a valid employee email address.")
            else:
                token = secrets.token_urlsafe(32)
                try:
                    client.rpc("create_business_invitation", {
                        "p_business_id": business_id,
                        "p_email": email.strip().lower(),
                        "p_role": invited_role,
                        "p_token": token,
                    }).execute()
                    st.session_state["new_employee_invitation"] = {
                        "email": email.strip().lower(), "role": invited_role, "token": token,
                    }
                    st.success("Invitation created. Share this one-time code with the employee.")
                except Exception as exc:
                    _show_error(exc)

    invitation = st.session_state.get("new_employee_invitation")
    if invitation:
        st.markdown(f"**Invitation for {invitation['email']} · {invitation['role'].title()}**")
        st.code(invitation["token"], language=None)
        st.caption("This code expires in 7 days and can be used once by the matching email account.")
        if st.button("Dismiss invitation code", key="dismiss_invitation_code"):
            st.session_state.pop("new_employee_invitation", None)
            st.rerun()

    with st.expander("Accept an invitation", expanded=False):
        with st.form("accept_business_invitation"):
            token = st.text_input("Invitation code", type="password")
            submitted = st.form_submit_button("Join business", type="primary")
        if submitted:
            try:
                client.rpc("accept_business_invitation", {"p_token": token.strip()}).execute()
                st.success("You have joined the business. Refreshing your workspace...")
                st.rerun()
            except Exception as exc:
                _show_error(exc)

    try:
        members = client.rpc("list_business_members", {"p_business_id": business_id}).execute().data or []
    except Exception as exc:
        st.error("Employee list could not be loaded.")
        st.caption(str(exc).splitlines()[0][:240])
        return

    if not members:
        st.info("No employee accounts have joined this business yet.")
        return

    st.dataframe(
        [{"Employee": row.get("full_name") or "—", "Email": row["email"],
          "Role": row["role"].title(), "Status": "Active" if row["is_active"] else "Inactive"}
         for row in members],
        hide_index=True, use_container_width=True,
    )

    st.markdown("##### Manage employee access")
    for member in members:
        if member["role"] == "owner":
            continue
        with st.container(border=True):
            left, right = st.columns([2, 1], vertical_alignment="center")
            with left:
                st.markdown(f"**{member.get('full_name') or member['email']}**")
                st.caption(f"{member['email']} · {member['role'].title()}")
            with right:
                can_manage = role == "owner" or member["role"] == "cashier"
                if not can_manage:
                    st.caption("Owner-only")
                    continue
                choices = ["cashier"] if role == "manager" else ["manager", "cashier"]
                current_role = member["role"]
                selected_role = st.selectbox(
                    "Role", choices, index=choices.index(current_role),
                    key=f"employee_role_{member['user_id']}",
                    label_visibility="collapsed",
                )
                if st.button("Save role", key=f"save_role_{member['user_id']}",
                             use_container_width=True, disabled=selected_role == current_role):
                    try:
                        client.rpc("set_business_member_role", {
                            "p_business_id": business_id,
                            "p_user_id": member["user_id"],
                            "p_role": selected_role,
                        }).execute()
                        st.success("Employee role updated.")
                        st.rerun()
                    except Exception as exc:
                        _show_error(exc)
                action_label = "Deactivate" if member["is_active"] else "Reactivate"
                if st.button(action_label, key=f"toggle_member_{member['user_id']}",
                             use_container_width=True):
                    try:
                        client.rpc("set_business_member_active", {
                            "p_business_id": business_id,
                            "p_user_id": member["user_id"],
                            "p_is_active": not member["is_active"],
                        }).execute()
                        st.success("Employee access updated.")
                        st.rerun()
                    except Exception as exc:
                        _show_error(exc)


def render(settings, business) -> None:
    page_heading("Settings", "Manage your business, branches, employees and regional preferences.")
    client = get_supabase(settings)
    business_id = business["id"]
    role = business["role"]

    st.markdown("#### Business profile")
    if role == "owner":
        currencies = _currency_options()
        timezones = _timezone_options()
        with st.form("save_business_settings"):
            name = st.text_input("Business name", value=business["name"])
            currency_codes = list(currencies)
            currency = st.selectbox(
                "Currency", currency_codes,
                index=currency_codes.index(business["currency_code"].strip())
                if business["currency_code"].strip() in currency_codes else 0,
                format_func=lambda code: currencies[code],
            )
            timezone_names = list(timezones)
            timezone_name = st.selectbox(
                "Timezone", timezone_names,
                index=timezone_names.index(business["timezone"])
                if business["timezone"] in timezone_names else 0,
                format_func=lambda zone: timezones[zone],
            )
            submitted = st.form_submit_button("Save business settings", type="primary")
        if submitted:
            if len(name.strip()) < 2:
                st.error("Business name must contain at least 2 characters.")
            else:
                try:
                    client.table("businesses").update({
                        "name": name.strip(), "currency_code": currency,
                        "timezone": timezone_name,
                        "updated_at": datetime.now(timezone.utc).isoformat(),
                    }).eq("id", business_id).execute()
                    st.success("Business settings saved.")
                    st.rerun()
                except Exception as exc:
                    _show_error(exc)
    else:
        st.text_input("Business name", value=business["name"], disabled=True)
        st.text_input("Currency", value=business["currency_code"], disabled=True)
        st.text_input("Timezone", value=business["timezone"], disabled=True)
        st.caption("Only the business owner can change workspace-wide settings.")

    st.divider()
    _render_branches(client, business, role)
    if role in ("owner", "manager"):
        st.divider()
        _render_employee_management(client, business, role)
    else:
        st.info("Employee and business administration are available to owners and managers.")

    st.markdown("#### Connection")
    st.success("Connected to Supabase. Your authenticated session and business access are active.")
    st.caption("Data access is restricted by your signed-in identity, business membership, role and database row-level security.")
