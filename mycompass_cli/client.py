"""Shared HTTP client with Blackbaud auth for the school CLI."""

from __future__ import annotations

import html
import json
import os
import re
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_DIR = Path("/Users/wesgr/Projects/personal/assistant")
load_dotenv(PROJECT_DIR / ".env")

BASE_URL = "https://ransomeverglades.myschoolapp.com"
CACHE_PATH = Path.home() / ".cache" / "school-session.json"
USER_ID = "6766903"
PERSONA_ID = "2"
SCHOOL_YEAR = "2025 - 2026"
DURATION_ID = "185172"
LEVEL_NUM = "1232"

EXCLUDED_CLASSES = {"LITERARY THEORY - 1"}
EXCLUDED_TYPES = {"Reading"}

JSON_OUTPUT: bool = False


def output(data: list | dict) -> None:
    """Print data as JSON when --json is active. Otherwise a no-op
    (caller should print formatted text before calling this)."""
    if JSON_OUTPUT:
        print(json.dumps(data, indent=2, default=str))

EMAIL = os.environ.get("SCHOOL_EMAIL", "")
PASSWORD = os.environ.get("SCHOOL_PASSWORD", "")


def strip_html(text: str) -> str:
    """Remove HTML tags and decode HTML entities."""
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def _save_cookies(cookies: dict[str, str]) -> None:
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cookies))


def _load_cookies() -> dict[str, str] | None:
    if not CACHE_PATH.exists():
        return None
    try:
        data = json.loads(CACHE_PATH.read_text())
        if isinstance(data, dict):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return None


def authenticate() -> dict[str, str]:
    """Use Playwright headless to log in and extract session cookies."""
    if not EMAIL or not PASSWORD:
        print(
            "Error: SCHOOL_EMAIL and SCHOOL_PASSWORD must be set"
            " in .env",
            file=sys.stderr,
        )
        sys.exit(1)

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print(
            "Error: playwright not installed."
            " Run: uv add playwright && uv run playwright install chromium",
            file=sys.stderr,
        )
        sys.exit(1)

    print("Authenticating...", file=sys.stderr)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context()
            page = ctx.new_page()

            page.goto(f"{BASE_URL}/app?svcid=edu")

            for _ in range(40):
                page.wait_for_timeout(2000)
                url = page.url

                if "/app/student" in url:
                    break

                if "#login" in url and "myschoolapp.com" in url:
                    try:
                        page.get_by_role(
                            "textbox", name="Email",
                        ).fill(EMAIL, timeout=3000)
                        page.get_by_role(
                            "button", name="Next",
                        ).click(timeout=3000)
                    except Exception:
                        pass
                    continue

                if "app.blackbaud.com/signin" in url:
                    try:
                        page.click(
                            "button:has-text('Ransom Everglades')",
                            timeout=3000,
                        )
                    except Exception:
                        pass
                    continue

                if (
                    "accounts.google.com" in url
                    and "identifier" in url
                ):
                    try:
                        page.fill(
                            "input[type='email']",
                            EMAIL.split("@")[0],
                            timeout=3000,
                        )
                        page.click(
                            "#identifierNext", timeout=3000,
                        )
                    except Exception:
                        pass
                    continue

                if (
                    "accounts.google.com" in url
                    and "challenge" in url
                ):
                    try:
                        page.fill(
                            "input[type='password']",
                            PASSWORD,
                            timeout=3000,
                        )
                        page.click(
                            "#passwordNext", timeout=3000,
                        )
                    except Exception:
                        pass
                    continue

            if "/app/student" not in page.url:
                print(
                    f"Auth failed. Final URL: {page.url}",
                    file=sys.stderr,
                )
                browser.close()
                sys.exit(1)

            raw_cookies = ctx.cookies(BASE_URL)
            cookies = {
                c["name"]: c["value"] for c in raw_cookies
            }
            browser.close()
    except Exception as exc:
        print(
            f"Error during authentication: {exc}",
            file=sys.stderr,
        )
        sys.exit(1)

    _save_cookies(cookies)
    print("Authenticated.", file=sys.stderr)
    return cookies


def get_client(cookies: dict[str, str] | None = None) -> httpx.Client:
    """Return an httpx client with valid session cookies."""
    if cookies is None:
        cookies = _load_cookies()
    if cookies is None:
        cookies = authenticate()

    return httpx.Client(
        base_url=BASE_URL,
        cookies=cookies,
        headers={"Accept": "application/json"},
        timeout=15,
    )


def _extract_csrf_token(client: httpx.Client) -> str:
    """Extract the __RequestVerificationToken from any portal page."""
    resp = client.get("/app/student?svcid=edu")
    match = re.search(
        r'__RequestVerificationToken[^>]*value="([^"]+)"', resp.text,
    )
    if not match:
        msg = "Could not extract CSRF token from portal page"
        raise RuntimeError(msg)
    return match.group(1)


def api_post(client: httpx.Client, path: str, body: dict) -> list | dict:
    """POST a JSON API path with CSRF token, re-authenticating if needed."""
    token = _extract_csrf_token(client)
    headers = {
        "Content-Type": "application/json",
        "RequestVerificationToken": token,
        "X-Requested-With": "XMLHttpRequest",
    }
    try:
        resp = client.post(path, json=body, headers=headers)
    except httpx.TimeoutException:
        msg = f"Request timed out: POST {path}"
        raise RuntimeError(msg) from None

    if resp.status_code in (401, 302, 403):
        cookies = authenticate()
        client.cookies = httpx.Cookies(cookies)
        token = _extract_csrf_token(client)
        headers["RequestVerificationToken"] = token
        try:
            resp = client.post(path, json=body, headers=headers)
        except httpx.TimeoutException:
            msg = f"Request timed out after re-auth: POST {path}"
            raise RuntimeError(msg) from None

    if resp.status_code >= 500:
        try:
            resp = client.post(path, json=body, headers=headers)
        except httpx.TimeoutException:
            msg = f"Request timed out on retry: POST {path}"
            raise RuntimeError(msg) from None

    resp.raise_for_status()

    try:
        return resp.json()
    except json.JSONDecodeError:
        msg = (
            f"Invalid JSON from POST {path}"
            f" (status {resp.status_code}):"
            f" {resp.text[:200]}"
        )
        raise RuntimeError(msg) from None


def api_get(client: httpx.Client, path: str) -> list | dict:
    """GET a JSON API path, re-authenticating if the session expired."""
    try:
        resp = client.get(path)
    except httpx.TimeoutException:
        msg = f"Request timed out: GET {path}"
        raise RuntimeError(msg) from None

    if resp.status_code in (401, 302, 403):
        cookies = authenticate()
        client.cookies = httpx.Cookies(cookies)
        try:
            resp = client.get(path)
        except httpx.TimeoutException:
            msg = f"Request timed out after re-auth: GET {path}"
            raise RuntimeError(msg) from None

    # Retry once on 5xx server errors
    if resp.status_code >= 500:
        try:
            resp = client.get(path)
        except httpx.TimeoutException:
            msg = f"Request timed out on retry: GET {path}"
            raise RuntimeError(msg) from None

    resp.raise_for_status()

    try:
        return resp.json()
    except json.JSONDecodeError:
        msg = (
            f"Invalid JSON from GET {path}"
            f" (status {resp.status_code}):"
            f" {resp.text[:200]}"
        )
        raise RuntimeError(msg) from None
