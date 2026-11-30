"""Solve reCAPTCHA v2 with Python requests (no browser) and the CapMonster Cloud SDK.

Usage:
    export CAPMONSTER_API_KEY=your_key
    python examples/solve_recaptcha_v2_requests.py
    python examples/solve_recaptcha_v2_requests.py --url https://your-site/form --field email=me@example.com
"""
from __future__ import annotations

import argparse
import asyncio

import requests
from capmonstercloudclient import CapMonsterClient, ClientOptions
from capmonstercloudclient.requests import RecaptchaV2Request

from form_parser import DEMO_URL, UA, build_payload, parse_recaptcha_form, require_api_key


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--url", default=DEMO_URL)
    p.add_argument("--field", action="append", default=[], help="extra form field NAME=VALUE")
    a = p.parse_args()

    client = CapMonsterClient(options=ClientOptions(api_key=require_api_key()))
    session = requests.Session()
    session.headers["User-Agent"] = UA  # the same UA is sent to CapMonster Cloud

    page = session.get(a.url, timeout=30)
    page.raise_for_status()
    form = parse_recaptcha_form(page.text, page.url)
    print(f"sitekey: {form['sitekey']}  form: {form['method'].upper()} {form['action']}")

    solution = asyncio.run(client.solve_captcha(
        RecaptchaV2Request(websiteUrl=page.url, websiteKey=form["sitekey"], userAgent=UA)))
    payload = build_payload(form["fields"], solution["gRecaptchaResponse"])
    payload.update(dict(f.split("=", 1) for f in a.field))

    send = session.post if form["method"] == "post" else session.get
    resp = send(form["action"], **({"data": payload} if form["method"] == "post" else {"params": payload}),
                headers={"Referer": page.url}, timeout=30)
    print(f"submitted: HTTP {resp.status_code}, {len(resp.text)} bytes")


if __name__ == "__main__":
    main()
