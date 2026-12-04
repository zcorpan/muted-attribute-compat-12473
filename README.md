# Compat impact of the `muted` content attribute models (whatwg/html#12473)

[#12389](https://github.com/whatwg/html/pull/12389) made the `muted` content attribute a live fallback: while script hasn't set `.muted`, adding the attribute mutes the element and removing it unmutes it. Firefox shipped that, then gated it to Nightly after [bug 2053586](https://bugzilla.mozilla.org/show_bug.cgi?id=2053586) (mirlo: `setAttribute("muted", "")` then `play()` after the user pressed play, which then played silently). This research measures which replacement model is web compatible. The old text ("when a media element is created with a `muted` attribute") can't simply come back: an element is always created before its attributes are set.

## What this research did

1. Built Firefox with a pref, `dom.media.muted-state.mode`, that switches between modes 0, 1 and 3 below (`patches/firefox-muted-modes.patch`), and checked each mode against Chrome Canary and Safari TP on 18 local test scenarios.
2. Searched HTTP Archive for desktop root pages ranked ≤ 1M whose scripts or HTML set or remove the `muted` attribute (46,934 pages), and sampled 2,888 of them.
3. Loaded each sampled page once in Firefox, clicking play controls, and logged every change to a media element's `muted` attribute. That narrowed the sample to the 120 pages where the modes could behave differently.
4. Loaded those 120 pages in each mode and compared whether the tab played sound. Pages with a difference were loaded 3 more times per mode to rule out noise.
5. Extrapolated the number of broken pages from the sample to all desktop root pages ranked ≤ 1M.

## Options

| Mode | Rule | `createElement` + `setAttribute` + append | `setAttribute` on a connected element | `removeAttribute` from a muted element | Tested on live pages (output label) |
|---|---|---|---|---|---|
| 0 release | The parser (after appending a token's attributes) and cloning set the muted state from the attribute. Chrome and Firefox release. | unmuted | no effect | no effect | yes (A, A2) |
| 1 nightly | Live fallback while the muted state is "default" (spec `main`, Firefox Nightly). | muted | mutes | unmutes, without the autoplay check | yes (m1) |
| 3 once | Resolve the state from the attribute once, at the first of: parser or clone (attribute present), connection, resource selection after the stable state, `play()` before the allowed-to-play check. Refined #12473; close to WebKit. | muted | no effect once resolved | no effect | yes (m3) |
| 2 connect | #12473 as written (43d7b65c): resolves on connection and in resource selection after the stable state. Mode 3 without the parser, clone and `play()` hooks. | muted | no effect once resolved | no effect | no |
| 4/5 always | Any add sets the state to true (5: and removal sets false), overriding a script-set `.muted`. | muted | mutes, even after `.muted = false` | 5: unmutes | no |

The output labels name each mode's loads in `out-compare/` and the other output directories. A and A2 are two loads of each page in mode 0, so differences between them are page noise. Mode 2 differs from mode 3 only where an element with the attribute is parsed or cloned and the attribute is removed before insertion (mode 2 unmutes; modes 0 and 3 don't), or is played before it's connected or loading (mode 2 checks autoplay as unmuted). It wasn't tested separately. An earlier reading of #12473 had it resolve when the parser appends `src`, before `muted`; the PR's resolve step runs after the stable state, so markup attribute order doesn't matter. The Common Crawl count below was made for that reading. Modes 4 and 5 mute mirlo just like mode 1 and additionally override script's choice, so they can only break more than mode 1; not tested.

## Summary

- **Mode 1** (spec `main`) breaks pages. In the sample, healthy-metal.com: a third-party testimonial video carousel adds `muted` to its connected videos at load, then plays them with sound when the user presses play. In mode 1 the five that script never unmuted play silently, with no mute control on the tile. Extrapolated: ~44 pages (1–432), 0.0068% (0.0002–0.067%) of desktop root pages ranked ≤ 1M; plus mirlo in the field. Removal unmuting without the autoplay check is also a hole in autoplay blocking (confirmed on a local page: audible at load with no user activation), though no sampled page hit it.
- **Mode 3** (once): nothing broken seen in 2,888 sampled pages that change the attribute from script, and no reproducible sound difference on the 119 compared pages. 95% upper bound ~338 pages, 0.052% of desktop root pages ranked ≤ 1M (0.72% of the pages that change the attribute). It mutes a detached element whose attribute script set before insertion or load, like Safari and unlike mode 0; in the sample that affected only elements that weren't playing sound anyway (mostly ad and preview players that play muted).
- **Mode 0** (release) is what Chrome and Firefox release ship, so it has no compat risk against them. It differs from Safari for script-created elements, and the interop test `sound-state.html` "content attribute set" (`createElement` + `setAttribute` + append ⇒ muted) would have to change.
- Field data: Chrome's `HTMLMediaElementMutedAttributeWouldMute` (6073, counts what mode 1 would mute) was ~0.3% of page loads in pre-stable channels; it isn't in an HTTP Archive crawl before 2027-01. Firefox's Glean counter is at ~1% of clients/day on release. Both measure exposure, not breakage; in the sample, most attribute changes the modes treat differently have no visible effect.

So mode 0 and mode 3 both fix the compat issue. Mode 3 keeps the behavior the interop test expects and matches Safari for script-created elements. A possible refinement ("3b"): Safari TP reflects the attribute through the `.muted` getter while the state is unresolved (detached `<video src>`, `setAttribute("muted", "")`, `.muted` read synchronously), where mode 3 gives false. It's audibly the same.

## How much the data can tell

- The sample is pages whose script or HTML bodies match a regex for setting or removing the attribute (46,934 of 646,703 desktop root pages ranked ≤ 1M). Code setting it with a computed name, or framework bindings the regex misses, aren't in the sample. React and most frameworks set the `.muted` property, which no option changes.
- All pages in the top-10k strata were loaded (888); the rest is 500 per rank bucket. Zero broken in 2,888 bounds mode 3 at 0.052% of all pages, which is coarse next to single-site breakage like mirlo.
- One load per page plus up to 3 clicks on play controls in the top document and in up to 2 allowlisted player iframes, after accepting a consent dialog. Logged-in pages, deep pages (mirlo's broken page is an album page, not a root page), players behind other interaction, and mobile aren't covered.
- Breakage was judged by the tab's sound indicator and the media element state. A page that plays muted but shows an unmute button isn't counted as broken.
- The modes 0/1/3 build is a prototype (`patches/firefox-muted-modes.patch`) checked on 18 local scenarios against Nightly, Chrome Canary 160 and Safari TP 255 (`sanity/`). It had no Safe Browsing keys; detection ran in Nightly with Safe Browsing on, and the build only loaded pages already loaded there.
- A Chrome counter for mode 3's difference from mode 0 (attribute added by script to a detached element before it loads, never followed by a `.muted` set, then played with user activation) would size the remaining risk.

## Scope

- Question: which spec model for the `muted` content attribute avoids the breakage that #12389's live fallback causes (whatwg/html#12473, bug 2053586).
- Options compared on live pages (Firefox prototype build, `dom.media.muted-state.mode`):
  - 0 release: the attribute counts only when the parser creates the element or when cloning (Chrome and Firefox release).
  - 1 nightly: live fallback while the muted state is "default" (spec `main`, Firefox Nightly).
  - 3 once: resolve the muted state from the attribute once, at the parser and clone hooks, on connection, in resource selection after the stable state, and in `play()` (close to WebKit).
  - Not tested: 2 (#12473 as written; mode 3 without the parser, clone and `play()` hooks) and 4/5 (any add mutes; ruled out by reasoning).
- Denominator: HTTP Archive 2026-11-01, desktop, root pages, rank ≤ 1M (646,703 pages, `queries/denominator.csv`).
- Hits: script or HTML bodies that set or remove the attribute (`queries/hits.sql`; 46,934 pages).
- Sample: 2,888 pages, seed 12473, 500 per rank bucket, all pages in smaller buckets (`crawl/sample.jsonl`).
- Detection: one load per page in mode 0 with a preload trace of every script change to a media element's `muted` attribute. Interaction is up to 3 clicks on play controls in the top-level document, then clicks into up to 2 embedded player iframes (allowlisted video and audio player embed URLs in `change.py`; never ads). Each frame click goes on a play control inside it, or on its center. A cookie consent dialog is accepted first, with a script click (known consent platforms, or an accept button inside a banner), so that embeds gated on consent load; a script click gives the page no user activation, so load-time autoplay isn't affected. No navigating links, no form submits.
- Comparison: the detection-positive pages (120; planned up to about 600), each loaded in mode 0 twice (A, A2: page noise), then modes 1 and 3. Recorded: the tab's sound indicator, autoplay blocking, and media element state.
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

Mode 1 changes the muted state when script changes the attribute on an element that's already connected or loading. Scripts do that to players they later play with sound or unmute (mirlo; the healthy-metal.com carousel), relying on the attribute doing nothing there, as in Chrome, Safari and Firefox release. Modes 0 and 3 both leave such elements alone. Mode 3's remaining difference from mode 0, muting a detached element whose attribute script set before insertion or load, is what Safari has shipped since 2014.

## 1. HTTP Archive and Common Crawl

HTTP Archive 2026-11-01 crawl, `crawl.requests`, desktop, root pages, rank ≤ 1M:

- `queries/sample_hits.sql` prototyped the regex on `sample_data.requests_10k` (`queries/sample_hits.json`).
- `queries/hits.sql`: script and HTML response bodies matching `setAttribute`/`setAttributeNS`/`toggleAttribute`/`removeAttribute` with `"muted"`, jQuery `.attr`/`.removeAttr("muted"`, `defaultMuted =`, and framework attribute bindings (`x-bind:muted`, `:muted=`, `?muted=${`, `[attr.muted]`). Output `queries/hits.jsonl` (snippets, one row per matching body) and `queries/hits.csv` (pages).
- `queries/denominator.sql`: root pages per rank bucket (`queries/denominator.csv`).

| | desktop |
|---|---|
| Root pages ranked ≤ 1M | 646,703 |
| With a body matching the regex | 46,934 (7.3%) |

Common Crawl CC-MAIN-2026-39, 12 WARCs from the local seeded pick (`~/git/commoncrawl/cc-data`), 255,716 HTML responses (all crawled URLs, not only root pages), parsed with `cc_markup.py` (`crawl/cc_markup.json`): 2,230 pages have a `<video>` or `<audio>` with `muted` in markup; 446 of them have `src` before `muted` and no `<source>`, 351 of those with `autoplay`. This was counted for a misreading of #12473 (see Options); no option measured here depends on markup attribute order.

## 2. Live comparison on a sample

`sample.py` drew 2,888 pages from `queries/hits.csv`, seed 12473, up to 500 per rank bucket (`crawl/sample.jsonl`). Firefox Nightly 163.0a1 (20261202095609), and the prototype build 163.0a1 (20261202121643) with `dom.media.muted-state.mode` 0, 1 and 3 (`change.py` SETUPS). All setups set `media.volume_scale` to 0, so the sound indicator still works but nothing is audible. DNS goes through Cloudflare's malware-blocking resolver, and pages it or `security/` lists aren't loaded.

The sanity check (`sanity_matrix.py`, `sanity/matrix.html`, 18 scenarios) matches each setup to its model: Nightly with the pref off and the build in mode 0 match Chrome Canary 160; Nightly with the pref on matches mode 1; mode 3 matches Safari TP 255 except the synchronous getter case above (`sanity/matrix-*.txt`).

- Detection (`out-detect/`, Nightly with the pref off, = mode 0): one visit per page with the trace in `change.py`. `classify.py` sorts each attribute change by what modes 1 and 3 would do with it (`out-detect/classes.jsonl`, `out-detect/classify.txt`). 31 pages failed to load. 120 pages had a change whose effect the trace doesn't rule out (`select_compare.py`): 61 with an add to a connected element (only mode 1 differs) and 62 with an add to a detached element (modes 1 and 3 differ). One page removed the attribute from an element muted by it, and it set `.muted` right after.
- Comparison (`out-compare/`): A, A2 (mode 0), m1 and m3 on those 120 pages, order rotated per page; one page failed. `compare_analyze.py` (`out-compare/compare.jsonl`, `out-compare/analyze.txt`): A2 vs A showed 1 lost and 1 gained sound (noise); m1 1 lost, 4 gained; m3 0 lost, 4 gained. The muted state right after the attribute change differed from A on 111 pages in m1 and 5 in m3.
- Recheck (`out-recheck/`, `crawl/recheck-pages.txt`): the 5 pages with a sound difference, 3 visits per mode. The 4 gained-sound pages had sound in mode 0 too, so those were noise. healthy-metal.com had sound in 3 of 3 mode 0 and mode 3 visits and in none of the mode 1 visits (`out/evidence/1118.json`: each visit's trace). thesaurus.com's AnyClip player had sound in 2 of 3 mode 0 visits, 0 of 3 in mode 1 and 1 of 3 in mode 3: not assessable.
- Ratings (`rate.py`, `out/review-m1.csv`, `out/review-m3.csv`) and extrapolation (`extrapolate.py`, `out/summary-m1.md`, `out/summary-m3.md`, `out/summary-m3-bound.md`).

Mode 1 (`out/summary-m1.md`):

| Stratum (rank ≤) | Pages | Sampled | Broken | No visible change | Not assessable |
|---|---|---|---|---|---|
| 1,000 | 114 | 114 | 0 | 114 | 0 |
| 5,000 | 380 | 380 | 0 | 374 | 6 |
| 10,000 | 394 | 394 | 0 | 387 | 7 |
| 50,000 | 2,708 | 500 | 0 (~0, 0–20) | 494 | 6 (~32, 12–70) |
| 100,000 | 2,848 | 500 | 0 (~0, 0–21) | 497 | 3 (~17, 4–50) |
| 500,000 | 18,447 | 500 | 0 (~0, 0–136) | 495 | 5 (~184, 60–428) |
| 1,000,000 | 22,043 | 500 | 1 (~44, 1–245) | 493 | 6 (~265, 97–572) |

| Group | Broken | No visible change | Not assessable |
|---|---|---|---|
| rank ≤ 1M | ~44 (1–432): 0.0068% (0.0002–0.067%) of all pages; 0.094% (0.002–0.92%) of hits | ~46,378 | ~512 (178–1,150): 0.079% of all pages |

Mode 3 (`out/summary-m3.md`, `out/summary-m3-bound.md`): the same table with 0 broken in every stratum; 95% upper bound ~338 pages, 0.052% of all pages, 0.72% of hits. Not assessable is the same as mode 1.

What's behind the ratings:

- Mode 1, broken: healthy-metal.com (rank ≤ 1M). A third-party testimonial video carousel adds `muted` to 11 connected videos at load and sets `.muted = false` on six; the other five play silently after the user presses play, with no mute control on the tile.
- Not assessable (both modes): 31 detection load failures, 1 comparison failure, and thesaurus.com (above).

## Query bytes

All on the 2026-11-01 crawl, run on 2026-12-02:

| Query | Bytes processed (TiB) |
|---|---|
| `queries/sample_hits.sql` (10k sample) | 0.131 |
| `queries/hits.sql` | 2.664 |
| `queries/denominator.sql` | ~0.001 |

## Reproduce

This research was done with version 0.41.0 (d04c5ca) of the [`httparchive` skill](https://github.com/zcorpan-ai/web-platform-skills/blob/main/docs/httparchive.md). The steps below are standalone and rerun the same analysis without the skill.

```sh
bq query --use_legacy_sql=false --format=json --max_rows=1000000 < queries/hits.sql > queries/hits.jsonl  # pages in queries/hits.csv
bq query --use_legacy_sql=false --format=csv < queries/denominator.sql > queries/denominator.csv
python3 sample.py queries/hits.csv crawl/sample.jsonl 12473 500 rank client
python3 -m venv .venv && .venv/bin/pip install selenium playwright pillow warcio
.venv/bin/python cc_markup.py crawl/cc_markup.json ~/git/commoncrawl/cc-data/CC-MAIN-2026-39/*.warc.gz
# Firefox build: in mozilla-firefox/firefox at db7adbb920ca, git apply --unidiff-zero patches/firefox-muted-modes.patch && ./mach build
N="/Applications/Firefox Nightly.app/Contents/MacOS/firefox"; B=<objdir>/dist/Nightly.app/Contents/MacOS/firefox
.venv/bin/python smoke_check.py firefox "$N"
.venv/bin/python sanity_matrix.py "$N" nightly-off nightly-on
.venv/bin/python sanity_matrix.py "$B" m0 m1 m3 --local-only
.venv/bin/python ref_matrix.py chrome "$CHROME_CANARY"; .venv/bin/python ref_matrix.py safari
.venv/bin/python run.py "$N" crawl/sample.jsonl out-detect --labels A=nightly-off --conc 12
.venv/bin/python classify.py out-detect A
.venv/bin/python select_compare.py out-detect crawl/sample.jsonl crawl/compare-pages.txt
.venv/bin/python run.py "$B" crawl/sample.jsonl out-compare --labels A=m0 A2=m0 m1=m1 m3=m3 --conc 5 --only crawl/compare-pages.txt --no-safe-browsing
.venv/bin/python compare_analyze.py out-compare
.venv/bin/python run.py "$B" crawl/sample.jsonl out-recheck --labels A=m0 B=m0 C=m0 m1a=m1 m1b=m1 m1c=m1 m3a=m3 m3b=m3 m3c=m3 --conc 5 --only crawl/recheck-pages.txt --no-safe-browsing
python3 rate.py
python3 extrapolate.py out/review-m1.csv crawl/sample-grouped.jsonl desktop=646703 > out/summary-m1.md
python3 extrapolate.py out/review-m3.csv crawl/sample-grouped.jsonl desktop=646703 > out/summary-m3.md
```

Selenium 4.54.0, geckodriver 0.37.1, Playwright 1.65.3 (Chrome reference only), Pillow 13.0.0. Nightly updated itself at the start of the first detection attempt; that attempt was discarded and rerun on 20261202095609 after the sanity matrix passed again. Live pages change, so a rerun won't match exactly. Screenshots (`out-recheck/shots/`) aren't committed: the difference is audio, and they show people's faces.

## License

MIT, see [LICENSE](LICENSE), for the scripts, analysis and text written for this research. Content from the crawl and the live web (`queries/`, `crawl/`, screenshots, page snippets) and third-party code (`vendor/`) belongs to its owners and isn't covered.

Patches are under the license of the code they modify. `patches/firefox-muted-modes.patch` is a zero-context diff against mozilla-firefox/firefox db7adbb920ca; apply it with `git apply --unidiff-zero`.
