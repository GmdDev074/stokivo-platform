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


def render(settings, business) -> None:
    page_heading("Settings", "Manage your business profile and regional preferences.")
    client = get_supabase(settings)
    business_id = business["id"]
    role = business["role"]
    currencies = _currency_options()
    timezones = _timezone_options()

    st.markdown("#### Business profile")
    if role == "owner":
        with st.form("save_business_settings"):
            name = st.text_input("Business name", value=business["name"])
            currency_codes = list(currencies)
            currency = st.selectbox(
                "Currency",
                currency_codes,
                index=currency_codes.index(business["currency_code"].strip())
                if business["currency_code"].strip() in currency_codes else 0,
                format_func=lambda code: currencies[code],
            )
            timezone_names = list(timezones)
            timezone_name = st.selectbox(
                "Timezone",
                timezone_names,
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
                        "name": name.strip(),
                        "currency_code": currency,
                        "timezone": timezone_name,
                        "updated_at": datetime.now(timezone.utc).isoformat(),
                    }).eq("id", business_id).execute()
                    st.success("Business settings saved.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc).splitlines()[0][:240])
    else:
        st.text_input("Business name", value=business["name"], disabled=True)
        st.text_input("Currency", value=business["currency_code"], disabled=True)
        st.text_input("Timezone", value=business["timezone"], disabled=True)
        st.caption("Only the business owner can change workspace-wide settings.")

    st.markdown("#### Branch")
    branch = business["selected_branch"]
    if role in ("owner", "manager"):
        with st.form("save_branch_settings"):
            branch_name = st.text_input("Branch name", value=branch["name"])
            address = st.text_input("Branch address", value=branch.get("address") or "")
            submitted = st.form_submit_button("Save branch details")
        if submitted:
            if len(branch_name.strip()) < 2:
                st.error("Branch name must contain at least 2 characters.")
            else:
                try:
                    client.table("branches").update({
                        "name": branch_name.strip(),
                        "address": address.strip() or None,
                    }).eq("id", branch["id"]).eq("business_id", business_id).execute()
                    st.success("Branch details saved.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc).splitlines()[0][:240])
    else:
        st.text_input("Branch name", value=branch["name"], disabled=True)
        st.text_input("Branch address", value=branch.get("address") or "", disabled=True)

    st.markdown("#### Connection")
    st.success("Connected to Supabase. Your authenticated session and business access are active.")
    st.caption("Data access is restricted by your signed-in identity, business membership, role and database row-level security.")
