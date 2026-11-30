"""Parse a reCAPTCHA v2 form from raw HTML with the standard library (no browser, no bs4)."""
from __future__ import annotations

import os
import re
from html.parser import HTMLParser
from urllib.parse import urljoin

DEMO_URL = "https://lessons.zennolab.com/captchas/recaptcha/v2_simple.php?level=high"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


class _FormParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.forms, self.sitekey, self._current = [], None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("data-sitekey") and not self.sitekey:
            self.sitekey = a["data-sitekey"]
        if tag == "form":
            self._current = {"action": a.get("action", ""), "method": (a.get("method") or "get").lower(),
                             "fields": {}, "has_captcha": False}
            self.forms.append(self._current)
        elif self._current is not None:
            if tag == "input" and a.get("name") and a.get("type", "text") not in ("submit", "button", "image"):
                self._current["fields"][a["name"]] = a.get("value", "")
            if "g-recaptcha" in (a.get("class") or "") or a.get("data-sitekey"):
                self._current["has_captcha"] = True

    def handle_endtag(self, tag):
        if tag == "form":
            self._current = None


def parse_recaptcha_form(html: str, page_url: str) -> dict:
    """Return sitekey, absolute action URL, method and default fields of the form holding the widget."""
    p = _FormParser()
    p.feed(html)
    sitekey = p.sitekey or (re.search(r"[?&]k=([\w-]{40})", html) or [None, None])[1]
    if not sitekey:
        raise ValueError("No reCAPTCHA v2 sitekey found in the HTML (is the widget rendered by JavaScript?)")
    form = next((f for f in p.forms if f["has_captcha"]), p.forms[0] if p.forms else
                {"action": "", "method": "post", "fields": {}})
    return {"sitekey": sitekey, "action": urljoin(page_url, form["action"] or page_url),
            "method": form["method"], "fields": dict(form["fields"])}


def build_payload(fields: dict, token: str) -> dict:
    """Most backends read `g-recaptcha-response`; the same value is what the widget would post."""
    return {**fields, "g-recaptcha-response": token}


def require_api_key(env: dict | None = None) -> str:
    key = ((os.environ if env is None else env).get("CAPMONSTER_API_KEY") or "").strip()
    if not key:
        raise SystemExit("CAPMONSTER_API_KEY is not set. Export it first, e.g. export CAPMONSTER_API_KEY=your_key")
    return key
