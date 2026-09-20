"""Verification pass, run before anything is published.

Three checks:
  1. Re-fetch every site a second time. A one-off timeout or slow render must not be
     reported as "invisible".
  2. Record who hosts each site (response headers). Lovable's pre-rendering can only apply
     to sites still served by Lovable; a site moved to other hosting cannot benefit from it.
  3. Note whether the page ships an empty root div, the signature of a client-rendered app.

    python 04_verify.py     # writes verification.json
"""
import json
import time
import urllib.request
from datetime import date

from importlib import import_module
m = import_module("02_measure") if False else None  # keep linters quiet; logic duplicated below

UA = "Mozilla/5.0 (compatible; GrowWithRam-Research/1.0; +https://growwithram.in)"
import re


def visible_words(html):
    text = re.sub(r"<(script|style|noscript|template)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    return len(text.split())


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return dict(r.headers), r.read().decode("utf-8", "ignore")


def host_of(headers, html):
    server = (headers.get("Server") or "").lower()
    keys = " ".join(headers.keys()).lower()
    if "x-vercel-id" in keys or "vercel" in server:
        return "Vercel"
    if "x-nf-request-id" in keys or "netlify" in server:
        return "Netlify"
    if "cf-ray" in keys or "cloudflare" in server:
        return "Cloudflare"
    if "lovable" in server or "lovable" in keys:
        return "Lovable"
    return server or "unknown"


def main():
    rows = json.load(open("results.json", encoding="utf-8"))["results"]
    out = []
    for r in rows:
        if r.get("status") != "measured":
            continue
        try:
            headers, html = fetch(r["url"])
            words = visible_words(html)
            out.append({
                "host": r["host"],
                "first_run_raw_words": r["raw_words"],
                "second_run_raw_words": words,
                "stable": abs(words - r["raw_words"]) <= max(10, 0.2 * r["raw_words"]),
                "served_by": host_of(headers, html),
                "empty_root_div": r.get("has_empty_root_div"),
                "verdict": r.get("verdict"),
            })
            print(f"{r['host']:34} run1={r['raw_words']:>5} run2={words:>5} "
                  f"served_by={out[-1]['served_by']:<12} stable={out[-1]['stable']}")
        except Exception as e:
            out.append({"host": r["host"], "error": f"{type(e).__name__}"})
            print(f"{r['host']:34} re-check failed: {type(e).__name__}")
        time.sleep(3)

    unstable = [o for o in out if o.get("stable") is False]
    print(f"\nsites whose word count changed between runs: {len(unstable)}")
    json.dump({"verified_on": str(date.today()), "checks": out},
              open("verification.json", "w", encoding="utf-8"), indent=2)
    print("-> verification.json")


if __name__ == "__main__":
    main()
