# Can AI crawlers read sites built with Lovable, Bolt and Replit?

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.23194287.svg)](https://doi.org/10.5281/zenodo.23194287)

The DOI above always opens the newest version on Zenodo. Version 1.0.0 (October 2026) has the older numbers, before the
corrections below; use version 1.1.0 or later.

Measured on **20 September 2026** by [Ramakrishnan S](https://growwithram.in). Everything here
is the working: the sampling rule, the measurement scripts, the raw results, and the pass that
re-checked them with different methods.

Write-up: **https://www.growwithram.in/blog/can-ai-crawlers-read-ai-built-sites**

## Corrections, 27 December 2026

- **Two of the 50 rows were not listings.** The script read the "Featured on" badge strip at the foot of Lovable's
  directory as if it were part of the list, so `startupfa.me` and `www.toolify.ai` were counted as Lovable-built sites.
  They are removed from every total below: 48 sites sampled and 30 judged, not 50 and 32. The number hidden is unchanged
  at 20. `data/sample.json`, `data/results.json` and `data/crosscheck.json` still hold all 50 rows. Leave those two out to
  get the totals here.
- The check command counted script code as words. Tried on the 21 sites that had sent under 20 words: one no longer
  loads, four now send their text and one only redirects to a parking page. Of the other 15, all still nearly empty, the
  old command passed 8. The new one below flagged all 15.
- The social-link filter matched `t.co` inside longer host names, so it dropped two real listings, one Lovable and one
  Bolt. The script is fixed for both faults. The dropped Lovable site had too little text to judge, so the result stays 20
  of 30. The dropped Bolt site was never measured.
- The `summary` block in `data/crosscheck.json` is out of date. Its `other_failures: 15` counts the 8 unreachable sites
  twice (the right figure is 7), and its `sites_under_20_words: 20` covers only the 34 sites measured end to end (21 of
  the 36 that could be fetched, without the two badge links).
- The notes on what was re-checked were cleaner than the data. They are rewritten below.

## The finding

48 sites listed in three public directories of AI-built sites were tested in two ways: once as a
plain HTTP request with no JavaScript (GPTBot, ClaudeBot and PerplexityBot do
not run JavaScript either, per [Vercel and MERJ](https://vercel.com/blog/the-rise-of-the-ai-crawler),
though a host may send them a finished copy; see Limits), and once in a headless
browser with JavaScript allowed (what a person sees).

| | Sites |
|---|---|
| Sampled | 48 |
| Measured end to end | 32 |
| Could not be reached | 8 |
| Blocked by their own robots.txt | 1 |
| Failed to fetch or render | 7 |
| **With enough content to judge** | **30** |
| **Hidden or mostly hidden without JavaScript** | **20 (67%)** |
| Text present in the HTML | 10 (33%) |

Of the 36 sites that could be fetched, **21 sent under 20 words**. 35 had a title tag and 34 a
meta description, but only **13 had an H1** in the HTML that arrived.

By tool, with the caveat that the per-tool numbers are far too small to rank one against another:

| Tool | Sampled | Judged | Hidden | Readable | Not reached |
|---|---|---|---|---|---|
| Lovable | 18 | 17 | 9 | 8 | 0 |
| Bolt | 17 | 9 | 7 | 2 | 5 |
| Replit | 13 | 4 | 4 | 0 | 3 |

## How the sample was chosen

No site was hand-picked, though one listing with a broken address was left out by hand. From each of three public directories, the outbound links were read
**in the order they appear in the page**, infrastructure and social hosts were dropped, one
entry was kept per host, and up to 20 were taken:

- https://madewithlovable.com/
- https://madewithbolt.com/
- https://madewithreplit.com/

Each directory listed fewer than 20: Lovable's gave 18, Bolt's 17 and Replit's 13.

## How each site was measured

1. `robots.txt` is fetched **with our own user agent** and obeyed. Google's rule is applied: a
   4xx means nothing was stated, so fetching is allowed; a 5xx means stay away.
2. One plain HTTP request, no JavaScript.
3. One headless-browser visit with JavaScript allowed.
4. Visible words in each are counted and compared.

Verdicts: under 50 words without JavaScript is *invisible*; under half the rendered text is
*partly visible*; otherwise *readable*. Sites with under 50 words even **with** JavaScript are
set aside rather than counted.

Politeness: one request per site per step, three seconds between sites, a user agent that says
who we are and links to the site, and no crawler impersonation.

## What was re-checked before publishing

An earlier run of this study reported sites as "blocked by robots.txt" when they were simply
unreachable: a bug in the fetching code. Re-running the same code proves nothing, so the
main numbers were checked again, mostly with different methods (`scripts/05_crosscheck.py`):

- text counted again with Python's HTML parser instead of regular expressions (on the 18 thin
  sites it found no more than two words where the first method found up to 11, because the first method also counted the
  page title; two borderline sites changed group, which would make it 21 of 30 hidden)
- each page loaded again in a browser with JavaScript switched off (all 18 thin sites
  stayed thin; one other differed widely, 60 words to 0)
- titles, descriptions and headings re-detected with the parser, on the sites that loaded both ways (no disagreements
  about which were present)
- all 18 Lovable sites fetched a second time (10 the same, 8 within 22 words, no verdict changed), in
  [`data/verification.json`](data/verification.json), which also holds one of the badge links and one site from an earlier run
- the arithmetic recomputed from the raw rows

One of the two badge links fell from 1,542 words to 21 with JavaScript off. It had its text in the HTML the fetcher received, but hides it with CSS until JavaScript
reveals it. That is a useful distinction: **crawlers read what is present in
the HTML, not what is visibly rendered.**

## Limits, stated plainly

- **48 sites is small**, and from three directories that list projects their makers submitted.
  It shows the pattern is common, not how common across everything built with these tools.
- **Homepages only.** Inner pages may differ.
- **Lovable pre-renders for verified crawlers.** Their
  [documentation](https://docs.lovable.dev/features/seo-aeo), checked 27 December 2026, says older React and Vite
  apps are pre-rendered on request, "only served to verified crawlers". This fetcher is
  on nobody's verified list, so for sites still hosted by Lovable, GPTBot may receive more than
  this measured. What it does show is what a plain fetcher on no such list received.
- **At least 14 of the 18 Lovable sites are hosted by Lovable.** Four use a lovable.app address, and on 27 December 2026
  ten more domains pointed to addresses Lovable uses. Seven of the eight Lovable sites that sent 11 words or fewer are
  among the 14, so a verified crawler may have received far more from them than this fetcher did.
- **Word counts are rough**; boilerplate inflates some totals. The 1%-versus-100% gap is far
  larger than that noise.

## Re-run it yourself

Requires Python 3.11+ and [Playwright](https://playwright.dev/python/):

```bash
pip install playwright
python -m playwright install chromium

cd scripts
python 01_collect_sample.py --refetch   # rebuild the sample from the live directories
python 02_measure.py                    # measure each site (about 15 minutes for 50)
python 03_report.py                     # print the summary
python 04_verify.py                     # fetch each site a second time
python 05_crosscheck.py                 # re-derive the results with different methods
```

`03_report.py` prints all 50 rows and counts tags on the 34 sites measured end to end. The totals above
leave out the two badge links and count tags on the 36 sites that could be fetched.

The directories change over time, so a fresh run will not sample exactly the same sites. The
sample used here is in [`data/sample.json`](data/sample.json), with the results in
[`data/results.json`](data/results.json) and the cross-check in
[`data/crosscheck.json`](data/crosscheck.json). The saved copies of the directory pages are not
redistributed here; `--refetch` fetches them again.

**If you re-run this and get different numbers, please open an issue.** That is what this repo
is for.

## Check your own site in 30 seconds

```bash
curl -sL https://yoursite.com/ | perl -0pe 's/<(script|style|noscript|template)\b.*?<\/\1>/ /gis; s/<!--.*?-->/ /gs; s/<[^>]+>/ /g' | wc -w
```

Under 50 words usually means a crawler that skips JavaScript gets almost nothing to read. Try an inner page too, not only the
homepage.

## About the sites named in the data

`data/results.json` names the hosts measured, so any single row can be re-checked. They are
public pages, measured with one polite request each, and nothing here is a judgement of the
people who built them: the point is that how a site is delivered decides
whether its words reach a crawler that skips JavaScript. A site's state can change at any time, and a re-run
may well produce a different result. If you own one of these sites and want it re-measured,
open an issue.

## Licence

Scripts: MIT (see [LICENSE](LICENSE)). The measurements are factual observations of public
pages; reuse them freely, and a link back to the write-up is appreciated.
