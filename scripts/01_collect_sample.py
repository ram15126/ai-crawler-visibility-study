"""Pick the sample of AI-built sites, by a rule anyone can repeat.

Sources: three public directories of sites built with a given AI builder.
    madewithlovable.com   (Lovable)
    madewithbolt.com      (Bolt)
    madewithreplit.com    (Replit)

Rule, applied identically to each: read the saved directory homepage, take every outbound
link in the order it appears in the HTML, drop infrastructure and social hosts, keep one
entry per host, and take the first 20. Nothing is hand-picked.

    python 01_collect_sample.py            # uses the saved directory HTML files
    python 01_collect_sample.py --refetch  # fetches the directories again
"""
import json
import re
import sys
import urllib.request
from datetime import date

UA = "Mozilla/5.0 (compatible; GrowWithRam-Research/1.0; +https://growwithram.in)"
PER_SOURCE = 20

SOURCES = [
    {"tool": "Lovable", "url": "https://madewithlovable.com/", "file": "directory.html", "own_host": "lovable"},
    {"tool": "Bolt", "url": "https://madewithbolt.com/", "file": "bolt_directory.html", "own_host": "bolt"},
    {"tool": "Replit", "url": "https://madewithreplit.com/", "file": "replit_directory.html", "own_host": "replit"},
]

SKIP = (
    "madewith", "fonts.googleapis", "fonts.gstatic", "googletagmanager", "google-analytics",
    "x.com", "twitter.com", "linkedin.com", "facebook.com", "instagram.com", "youtube.com",
    "github.com", "producthunt.com", "lovable.dev", "bolt.new", "replit.com", "vercel.com",
    "supabase.com", "stripe.com", "buymeacoffee", "gravatar", "netlify.com", "discord.",
    # Not project sites: community and writing platforms the directories link to.
    "reddit.com", "medium.com", "t.co", "youtu.be", "notion.so", "tiktok.com", "threads.",
)

# Hosts in the directories that are plainly broken links (typos in the listing).
MALFORMED = ("zombiepalooza.ap",)


def skipped(host):
    """Full domains must match the whole host or its parent domain; fragments (no dot, or ending in a dot) match anywhere."""
    return any((host == s or host.endswith("." + s)) if "." in s.strip(".") and not s.endswith(".") and not s.startswith("fonts.g")
               else s in host for s in SKIP)


def collect(source, refetch):
    if refetch:
        req = urllib.request.Request(source["url"], headers={"User-Agent": UA})
        html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
        open(source["file"], "w", encoding="utf-8").write(html)
    html = open(source["file"], encoding="utf-8", errors="ignore").read()
    # The badge strip at the foot of a directory is not a list of projects (corrected 27 December 2026).
    html = html.split("Featured on")[0]

    seen, sites = set(), []
    for url in re.findall(r'href="(https?://[^"]+)"', html):
        host = re.sub(r"^https?://", "", url).split("/")[0].lower()
        if skipped(host) or host in seen or host in MALFORMED:
            continue
        seen.add(host)
        sites.append({
            "tool": source["tool"],
            "host": host,
            "url": f"https://{host}/",
            "hosting": "builder subdomain" if source["own_host"] in host
                       else ("platform subdomain" if host.endswith((".netlify.app", ".vercel.app", ".pages.dev"))
                             else "own domain"),
        })
        if len(sites) == PER_SOURCE:
            break
    return sites


def main():
    refetch = "--refetch" in sys.argv
    all_sites = []
    for source in SOURCES:
        sites = collect(source, refetch)
        all_sites.extend(sites)
        print(f"{source['tool']:8} {len(sites)} sites from {source['url']}")

    out = {
        "collected_on": str(date.today()),
        "rule": f"first {PER_SOURCE} distinct outbound hosts per directory, in HTML order, "
                "infrastructure and social hosts removed",
        "sources": [{"tool": s["tool"], "url": s["url"]} for s in SOURCES],
        "sample_size": len(all_sites),
        "sites": all_sites,
    }
    json.dump(out, open("sample.json", "w", encoding="utf-8"), indent=2)
    print(f"\n{len(all_sites)} sites -> sample.json")


if __name__ == "__main__":
    main()
