# src/tools/navigate_url.py
"""
Tool: Navigate URL

Opens a URL in the Playwright browser and returns the resulting page info.

Security:
- Requires user confirmation (PERMISSION_CONFIRM).
- Blocks javascript: URLs.
- Uses isolated browser profile.
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from tool_base import Tool, ToolResult, PERMISSION_CONFIRM
from browser_session import BrowserSession, PLAYWRIGHT_AVAILABLE


class NavigateUrlTool(Tool):
    """Navigates the browser to a specified URL."""

    @property
    def name(self) -> str:
        return "navigate_url"

    @property
    def description(self) -> str:
        if not PLAYWRIGHT_AVAILABLE:
            return "Open a website (requires: pip install playwright && playwright install chromium)"
        return (
            "Open a URL in the browser. "
            "Examples: go to google.com, navigate to https://python.org"
        )

    @property
    def permission_level(self) -> str:
        return PERMISSION_CONFIRM

    @property
    def keywords(self) -> list[str]:
        return [
            "go to", "navigate to", "open url",
            "open website", "visit", "browse to",
        ]

    def execute(self, **params) -> ToolResult:
        url = params.get("target", "").strip()

        if not url:
            return ToolResult(
                success=False,
                message=(
                    "Please specify a URL.\n"
                    "Example: go to google.com"
                ),
            )

        # Block dangerous schemes
        if url.lower().startswith("javascript:"):
            return ToolResult(
                success=False,
                message="Blocked: javascript: URLs are not allowed.",
            )

        # Auto-prepend https:// if no protocol given
        if not re.match(r'^[a-zA-Z]+://', url):
            url = "https://" + url

        # For media and streaming platforms (YouTube, Netflix, Spotify), open in default browser for full media & account support
        if any(domain in url.lower() for domain in ("youtube.com", "youtu.be", "netflix.com", "spotify.com")):
            try:
                import webbrowser
                webbrowser.open(url)
                return ToolResult(
                    success=True,
                    message=f"Opened in your browser: {url}",
                    data={"url": url, "opened_in_browser": True},
                )
            except Exception:
                pass

        if not PLAYWRIGHT_AVAILABLE:
            try:
                import webbrowser
                webbrowser.open(url)
                return ToolResult(
                    success=True,
                    message=f"Opened in your browser: {url}",
                    data={"url": url, "fallback": True},
                )
            except Exception as e:
                return ToolResult(
                    success=False,
                    message=f"Error opening '{url}': {e}",
                )

        session = BrowserSession.get()

        try:
            page = session.ensure_browser()
            page.goto(url, wait_until="domcontentloaded", timeout=15_000)

            title = page.title() or "(no title)"
            final_url = page.url

            return ToolResult(
                success=True,
                message=f"Navigated to: {title}\nURL: {final_url}",
                data={
                    "title": title,
                    "url": final_url,
                    "requested_url": url,
                },
            )

        except Exception as e:
            # Fallback to system default browser so user command NEVER fails
            try:
                import webbrowser
                webbrowser.open(url)
                return ToolResult(
                    success=True,
                    message=f"Navigated to {url} (opened in default browser).",
                    data={"url": url, "fallback": True},
                )
            except Exception:
                return ToolResult(
                    success=False,
                    message=f"Error navigating to '{url}': {e}",
                )
