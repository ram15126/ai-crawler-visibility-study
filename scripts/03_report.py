"""Summarise results.json: counts, breakdowns and the per-site table for the article."""
import json
from collections import Counter

d = json.load(open("results.json", encoding="utf-8"))
rows = d["results"]

print(f"Measured on {d['measured_on']}  |  sites: {len(rows)}\n")

verdicts = Counter(r.get("verdict", r["status"]) for r in rows)
for v, n in verdicts.most_common():
    print(f"{n:2}/{len(rows)}  {v}")

judged = [r for r in rows if r.get("verdict") and "too little" not in r["verdict"]]
invisible = [r for r in judged if r["verdict"].startswith("invisible")]
partial = [r for r in judged if r["verdict"].startswith("partly")]
readable = [r for r in judged if r["verdict"].startswith("readable")]
print(f"\nOf the {len(judged)} sites with enough content to judge:")
print(f"  invisible or mostly hidden: {len(invisible) + len(partial)} "
      f"({round(100 * (len(invisible) + len(partial)) / len(judged))}%)")
print(f"  text present in the HTML:   {len(readable)} ({round(100 * len(readable) / len(judged))}%)")

print("\nBy hosting:")
for kind in ("own domain", "lovable.app subdomain"):
    grp = [r for r in judged if r["hosting"] == kind]
    bad = [r for r in grp if not r["verdict"].startswith("readable")]
    if grp:
        print(f"  {kind:24} {len(bad)}/{len(grp)} hidden or partly hidden")

print("\nSEO basics in the raw HTML (all measured sites):")
measured = [r for r in rows if r["status"] == "measured"]
for field, label in (("title", "has a title"), ("meta_description", "has a meta description"),
                     ("canonical", "has a canonical tag")):
    n = sum(1 for r in measured if r.get(field))
    print(f"  {label:26} {n}/{len(measured)}")
n_h1 = sum(1 for r in measured if r.get("h1_in_raw_html", 0) > 0)
print(f"  {'has an H1 without JS':26} {n_h1}/{len(measured)}")
n_root = sum(1 for r in measured if r.get("has_empty_root_div"))
print(f"  {'empty <div id=root> shell':26} {n_root}/{len(measured)}")

print("\nPer site (words without JavaScript / words with JavaScript):")
print(f"{'site':36} {'no JS':>7} {'with JS':>8} {'share':>7}  verdict")
for r in sorted(rows, key=lambda x: x.get("share_visible_without_js") if x.get("share_visible_without_js") is not None else 9):
    share = r.get("share_visible_without_js")
    print(f"{r['host']:36} {r.get('raw_words','-'):>7} {r.get('rendered_words','-'):>8} "
          f"{(str(round(share * 100)) + '%') if share is not None else '-':>7}  {r.get('verdict', r['status'])}")
