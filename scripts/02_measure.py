"""Measure what an AI crawler sees on each sampled site, versus what a person sees.

For every site in sample.json:
  1. robots.txt is read first and obeyed. A site that disallows us is skipped and recorded.
  2. One plain HTTP request, no JavaScript run. GPTBot, ClaudeBot and PerplexityBot do
     not run JavaScript either (Vercel/MERJ, Dec 2024), but a host may send them a finished copy.
  3. One headless-browser visit, JavaScript allowed. This is what a person sees.
  4. The two are compared.

Politeness: one request per site per step, an honest user-agent that says who we are and
links to the site, a pause between sites, and no Googlebot impersonation.

    python 02_measure.py            # writes results.json
"""
import json
import re
import time
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import date

UA = "Mozilla/5.0 (compatible; GrowWithRam-Research/1.0; +https://growwithram.in)"
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
PAUSE_SECONDS = 3
TIMEOUT = 30


def visible_words(html: str) -> int:
    """Words a text-only reader would get: scripts, styles and tags removed."""
    text = re.sub(r"<(script|style|noscript|template)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    text = re.sub(r"<!--.*?-->", " ", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"&[a-z]+;", " ", text)
    return len(text.split())


def tag(pattern: str, html: str):
    m = re.search(pattern, html, re.I | re.S)
    return m.group(1).strip() if m else None


def robots_allows(url: str) -> bool:
    """Fetch robots.txt with our own user-agent and apply it.

    Google's spec: 4xx means no restrictions were stated, so crawling is allowed; 5xx means
    back off. Python's RobotFileParser.read() fetches with its own identity, which many
    sites block, and then treats the 403 as a full disallow. So the fetch is done here.
    """
    parts = urllib.parse.urlsplit(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    req = urllib.request.Request(robots_url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code < 500               # 4xx: nothing stated -> allowed; 5xx: stay away
    except Exception:
        return None                       # site unreachable: not the same as being disallowed
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(body.splitlines())
    return rp.can_fetch(UA, url)


def fetch_raw(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.status, r.read().decode("utf-8", "ignore")


def measure(site, page):
    url, out = site["url"], dict(site)
    allowed = robots_allows(url)
    if allowed is None:
        out["status"] = "site unreachable (dns or connection failed)"
        return out
    if not allowed:
        out["status"] = "skipped: robots.txt disallows our user-agent"
        return out
    try:
        code, html = fetch_raw(url)
    except Exception as e:
        out["status"] = f"raw fetch failed: {type(e).__name__}"
        return out

    out.update({
        "http_status": code,
        "raw_words": visible_words(html),
        "title": tag(r"<title[^>]*>(.*?)</title>", html),
        "meta_description": tag(r'<meta[^>]+name="description"[^>]+content="([^"]*)"', html)
                            or tag(r'<meta[^>]+content="([^"]*)"[^>]+name="description"', html),
        "canonical": tag(r'<link[^>]+rel="canonical"[^>]+href="([^"]*)"', html),
        "h1_in_raw_html": len(re.findall(r"<h1[\s>]", html, re.I)),
        "has_empty_root_div": bool(re.search(r'<div id="root"\s*>\s*</div>', html, re.I)),
    })

    try:
        page.goto(url, wait_until="networkidle", timeout=TIMEOUT * 1000)
        time.sleep(1)
        rendered = page.inner_text("body")
        out["rendered_words"] = len(rendered.split())
        out["rendered_h1"] = page.locator("h1").count()
    except Exception as e:
        out["status"] = f"render failed: {type(e).__name__}"
        return out

    raw, ren = out["raw_words"], out["rendered_words"]
    out["share_visible_without_js"] = round(raw / ren, 3) if ren else None
    if ren < 50:
        out["verdict"] = "too little content to judge"
    elif raw < 50:
        out["verdict"] = "invisible: an AI crawler gets almost nothing"
    elif raw / ren < 0.5:
        out["verdict"] = "partly visible: most of the page needs JavaScript"
    else:
        out["verdict"] = "readable: the text is in the HTML"
    out["status"] = "measured"
    return out


def main():
    sample = json.load(open("sample.json", encoding="utf-8"))
    from playwright.sync_api import sync_playwright

    results = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(user_agent=BROWSER_UA, viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        for i, site in enumerate(sample["sites"], 1):
            r = measure(site, page)
            results.append(r)
            print(f"{i:2}. {r['host']:34} {r.get('verdict', r['status'])}"
                  f"  raw={r.get('raw_words','-')} rendered={r.get('rendered_words','-')}")
            time.sleep(PAUSE_SECONDS)
        browser.close()

    json.dump({"measured_on": str(date.today()), "user_agent": UA, "results": results},
              open("results.json", "w", encoding="utf-8"), indent=2)
    print("\n-> results.json")


if __name__ == "__main__":
    main()
