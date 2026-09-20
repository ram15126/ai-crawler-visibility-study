# Can AI crawlers read sites built with Lovable, Bolt and Replit?

Measured on **20 September 2026** by [Ramakrishnan S](https://growwithram.in). Everything here
is the working: the sampling rule, the measurement scripts, the raw results, and the pass that
re-checked them with different methods.

Write-up: **https://www.growwithram.in/blog/can-ai-crawlers-read-ai-built-sites**

## The finding

50 sites listed in three public directories of AI-built sites were fetched twice: once as a
plain HTTP request with no JavaScript (what GPTBot, ClaudeBot and PerplexityBot receive, per
[Vercel and MERJ](https://vercel.com/blog/the-rise-of-the-ai-crawler)), and once in a headless
browser with JavaScript allowed (what a person sees).

| | Sites |
|---|---|
| Sampled | 50 |
| Measured end to end | 34 |
| Dead (domain no longer resolves) | 8 |
| Blocked by their own robots.txt | 1 |
| Failed to fetch or render | 7 |
| **With enough content to judge** | **32** |
| **Hidden or mostly hidden without JavaScript** | **20 (62%)** |
| Text present in the HTML | 12 (38%) |

Of the 38 sites that answered at all, **21 sent under 20 words**. 37 had a title tag and 36 a
meta description, but only **15 had an H1** in the HTML that arrived.

By tool, with the caveat that the per-tool numbers are far too small to rank one against another:

| Tool | Sampled | Judged | Hidden | Readable | Dead |
|---|---|---|---|---|---|
| Lovable | 20 | 19 | 9 | 10 | 0 |
| Bolt | 17 | 9 | 7 | 2 | 5 |
| Replit | 13 | 4 | 4 | 0 | 3 |

## How the sample was chosen

No site was hand-picked. From each of three public directories, the outbound links were read
**in the order they appear in the page**, infrastructure and social hosts were dropped, one
entry was kept per host, and the first 20 were taken:

- https://madewithlovable.com/
- https://madewithbolt.com/
- https://madewithreplit.com/

Replit's directory lists fewer sites, so it contributed 13, and Bolt 17.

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

An earlier run of this study reported 13 sites as "blocked by robots.txt" when they were simply
unreachable: a bug in the fetching code. Re-running the same code proves nothing, so every
number was re-derived with different methods (`scripts/05_crosscheck.py`):

- text counted again with Python's HTML parser instead of regular expressions (agreed on all 34
  sites; on the thin ones the parser found **zero** words where the first method found up to 11)
- each page loaded again in a browser with JavaScript switched off (matched on 33 of 34)
- titles, descriptions and headings re-detected with the parser (no disagreements)
- every site fetched twice (same counts both times)
- the arithmetic recomputed from the raw rows

The one site that disagreed serves identical HTML to both fetchers but hides its text with CSS
until JavaScript reveals it. That is a useful distinction: **crawlers read what is present in
the HTML, not what is visibly rendered.**

## Limits, stated plainly

- **50 sites is small**, and from three directories that list projects their makers submitted.
  It shows the pattern is common, not how common across everything built with these tools.
- **Homepages only.** Inner pages may differ.
- **Lovable pre-renders for verified crawlers.** Their
  [documentation](https://docs.lovable.dev/tips-tricks/seo-geo) says older React and Vite apps
  get on-request pre-rendering "served only to verified search and AI crawlers". This fetcher is
  on nobody's verified list, so for sites still hosted by Lovable, GPTBot may receive more than
  this measured. What it does show is what **everything outside those allowlists** receives.
- **Hosting could not be determined.** Almost every site answers from behind Cloudflare.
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

The directories change over time, so a fresh run will not sample exactly the same 50 sites. The
sample used here is in [`data/sample.json`](data/sample.json), with the results in
[`data/results.json`](data/results.json) and the cross-check in
[`data/crosscheck.json`](data/crosscheck.json). The saved copies of the directory pages are not
redistributed here; `--refetch` fetches them again.

**If you re-run this and get different numbers, please open an issue.** That is what this repo
is for.

## Check your own site in 30 seconds

```bash
curl -s https://yoursite.com/ | sed -e 's/<[^>]*>/ /g' | tr -s ' \n' ' ' | wc -w
```

Under 50 words means an AI crawler gets nothing to read. Try an inner page too, not only the
homepage.

## About the sites named in the data

`data/results.json` names the hosts measured, so any single row can be re-checked. They are
public pages, measured with one polite request each, and nothing here is a judgement of the
people who built them: the point is that a default setting most makers never see decides
whether their words reach an AI crawler. A site's state can change at any time, and a re-run
may well produce a different result. If you own one of these sites and want it re-measured,
open an issue.

## Licence

Scripts: MIT (see [LICENSE](LICENSE)). The measurements are factual observations of public
pages; reuse them freely, and a link back to the write-up is appreciated.
