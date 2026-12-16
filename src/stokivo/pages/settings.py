from datetime import datetime, timezone
from zoneinfo import ZoneInfo, available_timezones

import streamlit as st
from babel.core import get_global
from babel.numbers import (
    get_currency_name,
    get_currency_symbol,
    get_territory_currencies,
)

from stokivo.ui.components import page_heading


def _currency_options() -> dict[str, str]:
    """Return current tender currencies used by territories worldwide."""
    territory_currencies = get_global("territory_currencies")
    codes: set[str] = set()

    # Let Babel apply CLDR currency validity dates. The raw global dataset
    # contains date representations that vary between Babel data releases.
    for territory in territory_currencies:
        codes.update(get_territory_currencies(territory, tender=True))

    return {
        code: (
            f"{code} — {get_currency_name(code, locale='en')} "
            f"({get_currency_symbol(code, locale='en')})"
        )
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
    default_value: str,
) -> None:
    """Render a native searchable selectbox with its search inside the menu."""
    option_values = list(options)
    current_value = st.session_state.get(state_key, default_value)

    if current_value not in options:
        current_value = default_value if default_value in options else option_values[0]

    st.selectbox(
        label,
        options=option_values,
        index=option_values.index(current_value),
        format_func=lambda value: options[value],
        key=state_key,
        help=f"Open the {label.lower()} dropdown and type to search its options.",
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
            "PKR",
        )
    with timezone_col:
        _render_searchable_select(
            "Timezone",
            timezone_options,
            "settings_timezone",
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
