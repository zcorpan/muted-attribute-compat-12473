-- Prototype on the 10k sample: script and HTML bodies that set or remove the muted content
-- attribute from script (or bind it as an attribute in a framework template).
WITH hits AS (
  SELECT client, page, is_root_page, rank, url, type,
    FARM_FINGERPRINT(response_body) AS fp,
    REGEXP_EXTRACT_ALL(response_body, r'''.{0,120}(?:setAttribute(?:NS)?\([^()]{0,40}?["'`]muted["'`]|toggleAttribute\(\s*["'`]muted["'`]|removeAttribute\(\s*["'`]muted["'`]|\.(?:attr|removeAttr)\(\s*["']muted["']|defaultMuted\s*=[^=]|x-bind:muted|\s:muted=|\?muted=\$\{|\[attr\.muted\]).{0,120}''') AS snippets
  FROM `httparchive.sample_data.requests_10k`
  WHERE type IN ('script', 'html')
    AND REGEXP_CONTAINS(response_body, r'''setAttribute(?:NS)?\([^()]{0,40}?["'`]muted["'`]|toggleAttribute\(\s*["'`]muted["'`]|removeAttribute\(\s*["'`]muted["'`]|\.(?:attr|removeAttr)\(\s*["']muted["']|defaultMuted\s*=[^=]|x-bind:muted|\s:muted=|\?muted=\$\{|\[attr\.muted\]''')
)
SELECT * FROM hits
