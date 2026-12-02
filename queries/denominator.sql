-- Desktop root pages per rank bucket, 2026-11-01 crawl.
SELECT rank, COUNT(0) AS pages FROM `httparchive.crawl.pages`
WHERE date = '2026-11-01' AND client = 'desktop' AND is_root_page
GROUP BY rank ORDER BY rank
