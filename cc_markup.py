# Common Crawl markup count for mode 2 (#12473 as written): media elements in markup whose `src`
# attribute comes before `muted` and that have no <source> child. Under mode 2 the parser's `src`
# append resolves the muted state to false before `muted` is appended, so these end up unmuted.
# Parses each page that has <video or <audio with html.parser (start tags, attribute order).
# Usage: cc_markup.py <out.json> <warc>...
import collections, html.parser, json, multiprocessing, re, sys
import cc

PRE = re.compile(rb'<(?:video|audio)\b', re.I)


class P(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.open = []  # media elements being parsed: dict
        self.done = []

    def handle_starttag(self, tag, attrs):
        if tag in ('video', 'audio'):
            names = [a for a, _ in attrs]
            self.open.append({'tag': tag, 'names': names, 'source': False})
        elif tag == 'source' and self.open:
            self.open[-1]['source'] = True

    def handle_endtag(self, tag):
        if tag in ('video', 'audio') and self.open:
            self.done.append(self.open.pop())

    def close(self):
        super().close()
        self.done += self.open


def scan(path):
    c = collections.Counter()
    for url, text in cc.html_responses(path):
        c['pages'] += 1
        if not PRE.search(text.encode('utf-8', 'ignore')[:3_000_000]):
            continue
        p = P()
        try:
            p.feed(text)
            p.close()
        except Exception:
            c['parse_error'] += 1
            continue
        els = p.done
        if not els:
            continue
        c['pages_media'] += 1
        kinds = set()
        for e in els:
            n = e['names']
            if 'muted' in n:
                kinds.add('muted')
                if 'src' in n and n.index('src') < n.index('muted') and not e['source']:
                    kinds.add('src_before_muted')
                    if 'autoplay' in n:
                        kinds.add('src_before_muted_autoplay')
                if 'autoplay' in n:
                    kinds.add('muted_autoplay')
        for k in kinds:
            c['pages_' + k] += 1
    return c


if __name__ == '__main__':
    out, warcs = sys.argv[1], sys.argv[2:]
    total = collections.Counter()
    with multiprocessing.Pool(4) as pool:
        for c in pool.imap_unordered(scan, warcs):
            total += c
            print(dict(c), flush=True)
    json.dump(dict(total), open(out, 'w'), indent=1)
    print(dict(total))
