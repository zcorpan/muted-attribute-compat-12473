# Compat impact of <change> (<org/repo#issue>)

<!-- Fill in or delete every comment and placeholder. Take each number from a committed file and
     say which. No billing project, account, job IDs, or costs; bytes processed only, in TiB. -->

Proposed change: <what changes, in one or two sentences; which cases differ and which don't>.

## Options

<!-- Only with more than one option or variant: a small table, one row each, with its rule and
     what it does to example inputs; where superseded options came from. One sentence on the
     runs: A and A2 unchanged (A2 measures page noise), B with the option applied. -->

## Summary

<!-- For a reader who decides on shipping and reads only this far. Per option: what shipping it
     would break (seen in the sample, found only by code review, unknown), on what share of all
     pages (and of pages using the feature, where telling); what's behind it (sites, libraries,
     patterns, fixes shipped upstream); how the field rate (use counters) compares. Real cases,
     not argument structure. -->

## How much the data can tell

<!-- Sample design and how its size was set; what the bounds support; what the crawl and method
     can't see (pages the crawl doesn't visit, interaction, logged-in state, special cases in the
     change, other engines); a use counter that would close the gap. -->

## Scope

- Question: which spec model for the `muted` content attribute avoids the breakage that #12389's live fallback causes (whatwg/html#12473, bug 2053586).
- Options compared in browser runs (Firefox prototype build, `dom.media.muted-state.mode`):
  - 0 release: the attribute counts only when the parser creates the element or when cloning (Chrome and Firefox release).
  - 1 nightly: live fallback while the muted state is "default" (spec `main`, Firefox Nightly).
  - 3 once: resolve the muted state from the attribute once, at the parser and clone hooks, on connection, in resource selection after the stable state, and in `play()` (close to WebKit).
  - Not run: 2 (#12473 as written; resolves during the parser's `src` append; counted in Common Crawl markup only) and 4/5 (any add mutes; argued, not run).
- Denominator: HTTP Archive 2026-11-01, desktop, root pages, rank ≤ 1M (646,703 pages, `queries/denominator.csv`).
- Hits: script or HTML bodies that set or remove the attribute (`queries/hits.sql`; 46,934 pages).
- Sample: 2,888 pages, seed 12473, 500 per rank bucket, all pages in smaller buckets (`crawl/sample.jsonl`).
- Detection: one load per page in mode 0 with a preload trace of every script change to a media element's `muted` attribute. Interaction is up to 3 clicks on play controls in the top-level document, then clicks into up to 2 embedded player iframes (allowlisted video and audio player embed URLs in `change.py`; never ads). Each frame click goes on a play control inside it, or on its center. A cookie consent dialog is accepted first, with a script click (known consent platforms, or an accept button inside a banner), so that embeds gated on consent load; a script click gives the page no user activation, so load-time autoplay isn't affected. No navigating links, no form submits.
- Comparison: about 600 detection-positive pages, each loaded in mode 0 twice (A, A2: page noise), then modes 1 and 3. Recorded: the tab's sound indicator, autoplay blocking, and media element state.
- Budget: 5 TiB of BigQuery. Stop early if mode 3 shows functional breakage well above the reference points.
- Firefox: Nightly 163 for the shipped pref; the prototype build from `patches/firefox-muted-modes.patch` for modes 0, 1 and 3.

## Spec history

- 2010–2011: `muted` was added on the `<input value>`/`defaultValue` model (W3C bug 10419, [ISSUE-146 decision](http://lists.w3.org/Archives/Public/public-html/2011Mar/0396.html), [28ae7c2](https://github.com/whatwg/html/commit/28ae7c2188338bdf324720fae39f47367ae34343)). It was read "when a media element is created", deliberately not live, so a UA-remembered mute wouldn't make the attribute appear in the DOM.
- Gecko read it only at parser creation from 2011 ([bug 689834](https://bugzilla.mozilla.org/show_bug.cgi?id=689834), [460ab09](https://github.com/mozilla-firefox/firefox/commit/460ab09e469f154d365168648bd09e9ecce508d7)); a first patch that reacted to attribute changes was dropped over the hysteresis it caused. Clones followed in 2024 ([bug 1424871](https://bugzilla.mozilla.org/show_bug.cgi?id=1424871)).
- Chromium moved from reading it at load to parse time in 2017 ([741c266](https://chromium.googlesource.com/chromium/src/+/741c2663fd3a6229921af43e7be926fd562016d4)); per mounirlamouri in [whatwg/html#4255](https://github.com/whatwg/html/issues/4255), developers then often reported that a script-set attribute no longer worked.
- WebKit reads it at the first connection or load ([145780@main](https://commits.webkit.org/145780@main), 2014), so that script-created elements work too; I found no compat motivation.
- [#12389](https://github.com/whatwg/html/pull/12389) (2026) made the attribute a live fallback while the muted state is "default", because "creation time" has no attributes ([#5013](https://github.com/whatwg/html/issues/5013)); compat wasn't discussed. [#12428](https://github.com/whatwg/html/pull/12428) stopped attribute changes from firing `volumechange`. Firefox shipped it, then gated it to Nightly after [bug 2053586](https://bugzilla.mozilla.org/show_bug.cgi?id=2053586).
- Past reports of script-set `muted` not working: Knockout attribute binding ([bug 1175707](https://bugzilla.mozilla.org/show_bug.cgi?id=1175707)), React ([facebook/react#6544](https://github.com/facebook/react/issues/6544), [facebook/react#10389](https://github.com/facebook/react/issues/10389)), WebKit [119537](https://bugs.webkit.org/show_bug.cgi?id=119537) and [259862](https://bugs.webkit.org/show_bug.cgi?id=259862).

## What breaks and why

<!-- Only if something breaks: the cause, traced to the spec or engine code, and each variant
     measured against the change's goal, with the one you'd recommend. The sections below hold
     the data; don't repeat it here. -->

## 1. HTTP Archive

<!-- If a Common Crawl corpus was used too: crawl, seed, WARC count, HTML responses, and which
     numbers come from it (cc.py pick/download). Its pages aren't only root pages. -->

<!-- Crawl date, table, clients, root and/or non-root pages. Each query file, what it selects
     (use counters with where they're incremented, or custom metric fields with a link to the
     metric's source at a commit), and its output file. -->

| | desktop | mobile |
|---|---|---|
| Pages crawled | | |
| <condition> | | |

## 2. Live comparison on a sample

<!-- sample.py's strata, seed, and size (sample.jsonl). The browser and version; the before and
     after setups (flags, build, or emulation, from change.py); the sanity check. compare.py's
     visits: A and A2 before, B after (before A2 on odd-numbered pages), crawl-like viewports, waits, what's
     recorded (scrubbed at capture); output in out/results.jsonl; DNS through Cloudflare's malware-blocking resolver,
     and pages it or security/ lists aren't loaded (not assessable).
     Adult pages flagged by nsfw_check.py (out/nsfw.csv). analyze.py's
     auto-ratings and how many pages were reviewed by hand (out/review/, out/review.csv);
     rechecks with recheck.py. -->

<!-- extrapolate.py output (out/summary.md): -->

| Stratum | Pages | Sampled | Broken | Worse | No visible change | Not assessable |
|---|---|---|---|---|---|---|

| Group | Broken | Worse | No visible change | Not assessable |
|---|---|---|---|---|

What's behind the ratings:

<!-- One bullet per stratum group and rating that matters: the pattern, named sites or
     libraries, the cause, and the review image (out/review/NNN.png) for the clearest case.
     Mark pages in out/nsfw.csv "(nsfw)" and link a repro test instead of an image. -->

## 3. Top-ranked pages

<!-- If the sample has few or no pages in the top rank buckets, run every top-ranked hit through
     the same steps (out-top<N>/) and report the results here. Otherwise delete this section. -->

## Query bytes

All on the <crawl date> crawl, run on <date>:

| Query | Bytes processed (TiB) |
|---|---|

## Reproduce

This run was done with version <version> of the [`httparchive` skill](https://github.com/zcorpan-ai/web-platform-skills/blob/main/docs/httparchive.md). The steps below are standalone and rerun the same analysis without the skill.

```sh
bq query --use_legacy_sql=false --format=csv --max_rows=1000000 < queries/hits.sql > queries/hits.csv
python3 sample.py queries/hits.csv sample.jsonl <seed> <n> <stratum-columns...>
python3 -m venv .venv && .venv/bin/pip install playwright selenium pillow nudenet pyobjc-framework-Vision  # Vision for ocr_check.py on macOS; elsewhere install tesseract. No `playwright install`: the scripts drive an installed Chrome
.venv/bin/python smoke_check.py chrome "$CHROME"
.venv/bin/python compare.py "$CHROME" sample.jsonl out
.venv/bin/python nsfw_check.py out
.venv/bin/python analyze.py out
# review out/review/*.png by hand and fill in the empty ratings in out/review.csv
python3 extrapolate.py out/review.csv sample.jsonl <client's total pages> > out/summary.md
.venv/bin/python recheck.py "$CHROME" <url> <desktop|mobile> <out.png>
```

<!-- Browser, Playwright, and Pillow versions; anything that changed during the run (run.log);
     that live pages change, so a rerun won't match exactly; that screenshots (out*/shots/)
     aren't committed and compare.py regenerates them. -->

## License

MIT, see [LICENSE](LICENSE), for the scripts, analysis and text written for this research. Content from the crawl and the live web (`queries/`, `crawl/`, screenshots, page snippets) and third-party code (`vendor/`) belongs to its owners and isn't covered.

Patches are under the license of the code they modify. `patches/firefox-muted-modes.patch` is a zero-context diff against mozilla-firefox/firefox db7adbb920ca; apply it with `git apply --unidiff-zero`.
