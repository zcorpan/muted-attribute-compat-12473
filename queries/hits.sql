-- Desktop root pages ranked <= 1M, 2026-11-01 crawl: script and HTML responses whose bodies set or
-- remove the muted content attribute from script, or bind it as an attribute in a template.
-- One row per matching response, with up to 5 snippets around the matches.
SELECT page, rank, url, type,
  FARM_FINGERPRINT(response_body) AS fp,
  LENGTH(response_body) AS body_len,
  ARRAY(
    SELECT s FROM UNNEST(REGEXP_EXTRACT_ALL(response_body, r'''.{0,120}(?:setAttribute(?:NS)?\([^()]{0,40}?["'`]muted["'`]|toggleAttribute\(\s*["'`]muted["'`]|removeAttribute\(\s*["'`]muted["'`]|\.(?:attr|removeAttr)\(\s*["']muted["']|defaultMuted\s*=[^=]|x-bind:muted|\s:muted=|\?muted=\$\{|\[attr\.muted\]).{0,120}''')) s WITH OFFSET o
    WHERE o < 5) AS snippets
FROM `httparchive.crawl.requests`
WHERE date = '2026-11-01' AND client = 'desktop' AND is_root_page AND rank <= 1000000
  AND type IN ('script', 'html')
  AND REGEXP_CONTAINS(response_body, r'''setAttribute(?:NS)?\([^()]{0,40}?["'`]muted["'`]|toggleAttribute\(\s*["'`]muted["'`]|removeAttribute\(\s*["'`]muted["'`]|\.(?:attr|removeAttr)\(\s*["']muted["']|defaultMuted\s*=[^=]|x-bind:muted|\s:muted=|\?muted=\$\{|\[attr\.muted\]''')
