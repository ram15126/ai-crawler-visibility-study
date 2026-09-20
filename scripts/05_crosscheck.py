"""Cross-check the results with different methods than the ones that produced them.

Why: the first run of this study reported 13 sites as "blocked by robots.txt" when they
were in fact unreachable. That was a bug in my own code, so re-running the same code is
not evidence. Each check below uses a different mechanism to reach the same number.

Checks
  A. Raw text, counted with Python's HTML parser instead of the regex used in 02_measure.
  B. The same page loaded in the real browser with JavaScript switched off. Note what this
     does and does not show: it measures *visible* text, while a crawler reads what is
     *present* in the HTML. A page can carry its text in the HTML and still hide it with CSS
     until JavaScript runs, which is why check B can read low on a page that is readable to a
     crawler. Disagreements are therefore inspected by hand, not averaged.
  C. Head tags found with the HTML parser instead of regex.
  D. robots.txt state re-derived, separating "disallowed" from "unreachable".
  E. Arithmetic in the report recomputed from the raw rows.

Agreement is reported per site. Anything that disagrees is printed for a human to look at.

    python 05_crosscheck.py        # writes crosscheck.json
"""
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import date
from html.parser import HTMLParser

UA = "Mozilla/5.0 (compatible; GrowWithRam-Research/1.0; +https://growwithram.in)"
BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


class TextExtractor(HTMLParser):
    """Independent text extraction: a real parser, not a regex."""

    SKIP = {"script", "style", "noscript", "template", "svg", "head"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.depth, self.title, self.in_title = [], 0, None, False
        self.meta_description, self.canonical, self.h1_count = None, None, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in self.SKIP:
            self.depth += 1
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.h1_count += 1
        if tag == "meta" and (a.get("name") or "").lower() == "description":
            self.meta_description = a.get("content")
        if tag == "link" and "canonical" in (a.get("rel") or ""):
            self.canonical = a.get("href")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.depth:
            self.depth -= 1
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title and not self.title:
            self.title = data.strip()
        if not self.depth:
            self.parts.append(data)

    @property
    def words(self):
        return len(" ".join(self.parts).split())


def robots_state(url):
    parts = urllib.parse.urlsplit(url)
    req = urllib.request.Request(f"{parts.scheme}://{parts.netloc}/robots.txt",
                                 headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body = r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return "allowed (nothing stated)" if e.code < 500 else "server error"
    except Exception:
        return "unreachable"
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(body.splitlines())
    return "allowed" if rp.can_fetch(UA, url) else "disallowed"


def main():
    data = json.load(open("results.json", encoding="utf-8"))
    rows = data["results"]
    measured = [r for r in rows if r.get("status") == "measured"]

    from playwright.sync_api import sync_playwright
    checks, disagreements = [], []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        # JavaScript switched off: this is the independent view of "what a crawler sees".
        ctx = browser.new_context(user_agent=BROWSER_UA, java_script_enabled=False)
        page = ctx.new_page()

        for r in measured:
            c = {"host": r["host"], "tool": r["tool"], "verdict": r["verdict"],
                 "regex_raw_words": r["raw_words"], "rendered_words": r["rendered_words"]}
            try:
                req = urllib.request.Request(r["url"], headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=30) as resp:
                    html = resp.read().decode("utf-8", "ignore")
                ex = TextExtractor()
                ex.feed(html)
                c.update({"parser_raw_words": ex.words, "parser_title": bool(ex.title),
                          "parser_meta": bool(ex.meta_description), "parser_h1": ex.h1_count})
            except Exception as e:
                c["parser_error"] = type(e).__name__

            try:
                page.goto(r["url"], wait_until="domcontentloaded", timeout=30000)
                time.sleep(1)
                c["browser_js_off_words"] = len(page.inner_text("body").split())
            except Exception as e:
                c["browser_js_off_error"] = type(e).__name__

            c["robots_state"] = robots_state(r["url"])

            # Do the three ways of counting "what arrives" agree on the verdict?
            counts = [v for v in (c.get("parser_raw_words"), c.get("browser_js_off_words")) if v is not None]
            c["all_methods_agree_it_is_thin"] = all(v < 50 for v in counts + [r["raw_words"]]) \
                if r["verdict"].startswith("invisible") else None
            c["all_methods_agree_it_is_readable"] = all(v >= 50 for v in counts + [r["raw_words"]]) \
                if r["verdict"].startswith("readable") else None
            if c["all_methods_agree_it_is_thin"] is False or c["all_methods_agree_it_is_readable"] is False:
                disagreements.append(c)
            # Head tags: regex vs parser
            if c.get("parser_title") is not None and bool(r.get("title")) != c["parser_title"]:
                disagreements.append({"host": r["host"], "issue": "title detection differs"})
            if c.get("parser_h1") is not None and (r.get("h1_in_raw_html", 0) > 0) != (c["parser_h1"] > 0):
                disagreements.append({"host": r["host"], "issue": "h1 detection differs"})

            checks.append(c)
            print(f"{r['host']:34} regex={r['raw_words']:>5} parser={c.get('parser_raw_words','-'):>5} "
                  f"js_off={c.get('browser_js_off_words','-'):>5} robots={c['robots_state']}")
            time.sleep(2)
        browser.close()

    # E. recompute the headline numbers from the rows themselves
    judged = [r for r in rows if r.get("verdict") and "too little" not in r["verdict"]]
    hidden = [r for r in judged if not r["verdict"].startswith("readable")]
    summary = {
        "sites_in_sample": len(rows),
        "measured": len(measured),
        "unreachable": sum(1 for r in rows if "unreachable" in r.get("status", "")),
        "robots_disallowed": sum(1 for r in rows if "disallows" in r.get("status", "")),
        # "unreachable" also contains the word "failed", so it is excluded here to avoid
        # counting those sites twice (a bug in the first version of this summary).
        "other_failures": sum(1 for r in rows
                              if "failed" in r.get("status", "") and "unreachable" not in r.get("status", "")),
        "judged": len(judged),
        "hidden_or_partly": len(hidden),
        "hidden_share_percent": round(100 * len(hidden) / len(judged)) if judged else None,
        "sites_under_20_words": sum(1 for r in measured if r["raw_words"] < 20),
    }
    print("\nRecomputed summary:", json.dumps(summary, indent=2))
    print(f"\nDisagreements needing a human look: {len(disagreements)}")
    for d in disagreements:
        print("  ", d)

    json.dump({"checked_on": str(date.today()), "summary": summary,
               "disagreements": disagreements, "checks": checks},
              open("crosscheck.json", "w", encoding="utf-8"), indent=2)
    print("-> crosscheck.json")


if __name__ == "__main__":
    main()
