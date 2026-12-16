from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo, available_timezones

import streamlit as st
from babel.core import get_global
from babel.numbers import get_currency_name, get_currency_symbol

from stokivo.ui.components import page_heading


def _as_date(value) -> date | None:
    """Normalize Babel validity dates across Babel data versions."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value)
    raise TypeError(f"Unsupported currency validity date: {type(value).__name__}")


def _currency_options() -> dict[str, str]:
    """Return current tender currencies used by territories worldwide."""
    today = datetime.now(timezone.utc).date()
    territory_currencies = get_global("territory_currencies")
    codes: set[str] = set()

    for entries in territory_currencies.values():
        for code, start_date, end_date, is_tender in entries:
            if not is_tender:
                continue
            starts = _as_date(start_date)
            ends = _as_date(end_date)
            if (starts is None or starts <= today) and (ends is None or ends >= today):
                codes.add(code)

    return {
        code: f"{code} — {get_currency_name(code, locale='en')} ({get_currency_symbol(code, locale='en')})"
        for code in sorted(codes)
    }


def _timezone_options() -> dict[str, str]:
    """Return IANA time zones with their current UTC offsets."""
    options: dict[str, str] = {}
    now = datetime.now(timezone.utc)

    for zone_name in sorted(available_timezones()):
        try:
            local_time = now.astimezone(ZoneInfo(zone_name))
            offset = local_time.strftime("%z")
            formatted_offset = f"UTC{offset[:3]}:{offset[3:]}" if offset else "UTC"
            options[zone_name] = f"{zone_name} ({formatted_offset})"
        except (ValueError, KeyError):
            continue

    return options


def _render_searchable_select(
    label: str,
    options: dict[str, str],
    state_key: str,
    search_key: str,
    default_value: str,
) -> None:
    st.text_input(
        f"Search {label.lower()}",
        key=search_key,
        placeholder=f"Type to search {label.lower()}...",
    )
    search_term = st.session_state[search_key].strip().casefold()
    filtered = [
        value
        for value, display in options.items()
        if not search_term
        or search_term in value.casefold()
        or search_term in display.casefold()
    ]

    current_value = st.session_state.get(state_key, default_value)
    if current_value in options and current_value not in filtered:
        filtered.insert(0, current_value)

    if not filtered:
        st.info(f"No {label.lower()} found. Try another search.")
        return

    if current_value not in filtered:
        current_value = default_value if default_value in filtered else filtered[0]

    st.selectbox(
        label,
        options=filtered,
        index=filtered.index(current_value),
        format_func=lambda value: options[value],
        key=state_key,
    )


def render(settings) -> None:
    page_heading("Settings", "Business details and application configuration.")

    st.markdown("#### Workspace")
    st.text_input("Business name", value="Green Basket Market")
    st.text_input("Primary branch", value="Main branch")

    currency_options = _currency_options()
    timezone_options = _timezone_options()

    st.markdown("#### Regional preferences")
    currency_col, timezone_col = st.columns(2)
    with currency_col:
        _render_searchable_select(
            "Currency",
            currency_options,
            "settings_currency",
            "settings_currency_search",
            "PKR",
        )
    with timezone_col:
        _render_searchable_select(
            "Timezone",
            timezone_options,
            "settings_timezone",
            "settings_timezone_search",
            "Asia/Karachi",
        )

    st.caption(
        "Currency and timezone selections currently apply to this Streamlit session. "
        "Saving them to a business profile will be enabled with workspace settings persistence."
    )

    st.markdown("#### Connection")
    if settings.supabase_ready:
        st.success("Supabase credentials are configured. Authentication and business membership are still pending.")
    else:
        st.warning("Supabase is not configured. The app is running in sample-data mode.")
    st.caption("Keep credentials in Streamlit secrets or environment variables. Never expose service-role keys.")
