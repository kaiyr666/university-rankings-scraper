"""
Browser tools implemented with Playwright.
Tool names and signatures mirror the MCP Playwright server interface.
"""

import time as time_module
from typing import Any

from playwright.sync_api import (
    Browser,
    BrowserContext,
    Page,
    Playwright,
    sync_playwright,
)

_playwright: Playwright | None = None
_browser: Browser | None = None
_context: BrowserContext | None = None
_page: Page | None = None


def _get_page() -> Page:
    global _playwright, _browser, _context, _page

    if _page is None:
        _playwright = sync_playwright().start()
        _browser = _playwright.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
            ],
        )
        _context = _browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/122.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1920, "height": 1080},
            locale="en-US",
        )
        # Mask automation signals
        _context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )
        _page = _context.new_page()

    return _page


def browser_navigate(url: str) -> dict[str, Any]:
    """Navigate to a URL. Returns url, title, and HTTP status code."""
    page = _get_page()
    try:
        response = page.goto(url, wait_until="domcontentloaded", timeout=30_000)
        return {
            "url": page.url,
            "title": page.title(),
            "status": response.status if response else None,
        }
    except Exception as exc:
        return {"error": str(exc), "url": page.url}


def browser_snapshot() -> dict[str, Any]:
    """Capture the current page title, URL, and visible text content."""
    page = _get_page()
    try:
        content: str = page.evaluate("() => document.body.innerText")
        return {
            "url": page.url,
            "title": page.title(),
            "content": content[:6000],
        }
    except Exception as exc:
        return {"error": str(exc)}


def browser_evaluate(function: str) -> dict[str, Any]:
    """
    Execute a JavaScript function on the current page and return the result.
    The function must be a JS arrow function string, e.g. '() => document.title'.
    """
    page = _get_page()
    try:
        result = page.evaluate(function)
        return {"result": result}
    except Exception as exc:
        return {"error": str(exc)}


def browser_wait_for(time: float) -> dict[str, Any]:
    """Wait for the given number of seconds."""
    time_module.sleep(time)
    page = _get_page()
    return {
        "waited_seconds": time,
        "current_url": page.url,
        "current_title": page.title(),
    }
