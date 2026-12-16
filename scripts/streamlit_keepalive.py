from __future__ import annotations

import os
import re
import sys
import time
from urllib.parse import urlparse

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


APP_URL = os.getenv(
    "APP_URL", "https://stokivo-platform.streamlit.app/"
).strip()
HOLD_SECONDS = max(0, int(os.getenv("KEEPALIVE_HOLD_SECONDS", "25")))
NAV_TIMEOUT_MS = int(os.getenv("KEEPALIVE_NAV_TIMEOUT_MS", "60000"))
WAKE_TIMEOUT_MS = int(os.getenv("KEEPALIVE_WAKE_TIMEOUT_MS", "180000"))

WAKE_BUTTON = re.compile(r"yes,\s*get this app back up!?$", re.IGNORECASE)


def main() -> int:
    parsed = urlparse(APP_URL)
    if parsed.scheme != "https" or not parsed.netloc:
        print("APP_URL must be a valid HTTPS URL.", file=sys.stderr)
        return 2

    websocket_urls: list[str] = []
    console_errors: list[str] = []

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.set_default_timeout(15_000)
        page.on("websocket", lambda websocket: websocket_urls.append(websocket.url))
        page.on(
            "console",
            lambda message: console_errors.append(message.text)
            if message.type == "error"
            else None,
        )

        try:
            print(f"Opening Stokivo: {APP_URL}")
            response = page.goto(
                APP_URL,
                wait_until="domcontentloaded",
                timeout=NAV_TIMEOUT_MS,
            )
            if response is not None:
                print(f"Initial document response: HTTP {response.status}")

            wake_button = page.get_by_role("button", name=WAKE_BUTTON)
            try:
                wake_button.wait_for(state="visible", timeout=8_000)
                print("Streamlit sleep screen detected; requesting app wake-up.")
                wake_button.click()
            except PlaywrightTimeoutError:
                print("No sleep-screen wake-up button detected.")

            deadline = time.monotonic() + WAKE_TIMEOUT_MS / 1000
            while time.monotonic() < deadline:
                streamlit_sockets = [
                    url for url in websocket_urls
                    if "_stcore/stream" in url or "_stcore" in url
                ]
                if streamlit_sockets:
                    break

                # A wake-up screen can appear after the initial document load.
                try:
                    button = page.get_by_role("button", name=WAKE_BUTTON)
                    if button.is_visible():
                        print("Wake-up prompt appeared; clicking it.")
                        button.click()
                except PlaywrightTimeoutError:
                    pass

                page.wait_for_timeout(1_000)

            streamlit_sockets = [
                url for url in websocket_urls
                if "_stcore/stream" in url or "_stcore" in url
            ]
            if not streamlit_sockets:
                print(
                    "The browser did not establish a Streamlit app WebSocket "
                    "within the configured timeout.",
                    file=sys.stderr,
                )
                if console_errors:
                    print("Browser console errors:")
                    for error in console_errors[-10:]:
                        print(f"  {error}")
                return 1

            print("Streamlit application WebSocket connected.")
            if HOLD_SECONDS:
                print(f"Keeping the browser session open for {HOLD_SECONDS} seconds.")
                page.wait_for_timeout(HOLD_SECONDS * 1000)

            print("Stokivo keep-alive check completed successfully.")
            return 0
        except Exception as exc:
            print(f"Keep-alive browser check failed: {exc}", file=sys.stderr)
            if console_errors:
                print("Browser console errors:")
                for error in console_errors[-10:]:
                    print(f"  {error}")
            return 1
        finally:
            browser.close()


if __name__ == "__main__":
    raise SystemExit(main())
