# OpenLinx workflow

Tested with OpenLinx 0.1.0rc1, schema 1. Use the installed OpenLinx skill or `linx --help` for version-specific operations. Keep this skill separate from OpenLinx's generated skill directory. A saved SQLite crawl works without the CLI.

## Select and qualify one snapshot

Identify the correct workspace, crawl ID or exact file. Check `linx summary --crawl ID`, `linx issues --crawl ID` and `linx page --crawl ID URL` when available. For a database without the CLI, inspect the crawl metadata and relevant URL rows read-only. Check scope, mode, start, exclusions, caps, query handling, stop reason, warnings, skips and parser failures. Avoid dumping configurations, headers, cookies and command lines. If a new crawl is needed, stay within the authorized scope and rate. A list or sitemap crawl alone seldom covers all routes from a start page.

Read selected settings only. Cross-check actual counts with `SELECT fetch_state, count(*) FROM urls GROUP BY fetch_state`. The counters in `crawl_runs` can reflect a previous heartbeat. Missing JSON fields remain unknown.

```sql
SELECT id, state, stop_reason,
       json_extract(config, '$.crawl.max_urls') AS max_urls,
       json_extract(config, '$.crawl.max_depth') AS max_depth,
       json_extract(config, '$.crawl.max_redirects') AS max_redirects,
       json_extract(config, '$.crawl.ignore_robots') AS ignore_robots,
       json_extract(config, '$.crawl.follow_nofollow') AS follow_nofollow
FROM crawl
```

Use [reachability](reachability.md) for the read-only analyzer, target depths, scope comparisons and simulations. Leave SQLite journal files in their normal location. Avoid sharing raw JSON. For very large crawls use scoped SQL and state the coverage limit.

- Default to the single recorded seed. Repeated `--entry` values model the union of entrances and replace the default. Inspect `entries[].terminal_state` before interpreting `unverified_entry`. Failed entries disable restricted comparisons and simulations.
- Use `urls.url` keys. Check `pages.declared_language` against paths and actual content before defining language sets. Compare `within.listed` with `within.matched`.
- Only pass available columns to SQL. For a reduced snapshot, inspect the schema first. Keep an existing calculation and its crawl ID together.

## Read the results

The graph contains internal, in-scope URLs. It uses non-self `hyperlink` rows (anchor or area with href) from parsed HTTP 200 responses and HTTP 301, 302, 303, 307 and 308 redirects with an in-scope destination. Hyperlinks cost one step. Redirects cost zero. Cycles terminate. This measures structural navigation. A path may end at a failed request. The script ignores routes out of scope and back, refreshes, controls without recorded hyperlinks and hyperlinks on error pages.

| Output | Meaning and check |
|---|---|
| `fetch_counts` | Separate counts for in-scope internal URLs, excluded internal URLs and external URLs, by request state. A queue can contain all three. `linked_queued` is evidence of a recorded hyperlink to an untested endpoint. |
| `within.inventory_parsed_200` | Among fully parsed inventory URLs, separate those outside the allowed set, those lacking any observed path, those reachable inside the set and those requiring a detour through an excluded URL. Check `within.groups.requires_exit` for example full routes. A target outside the set is not a detour. |
| `scope_url_states` | All in-scope internal URL states including assets. `not_parsed` can be a file download. `partial_parse` covers a truncated response or extractor failure. Recorded links from a partially parsed 200 can still contribute paths. Inspect the affected responses. |
| `reached_parsed_200` and `clicks_to_parsed_200` | Fully parsed HTTP 200 destinations reached, including entries and non-indexable pages. Divide by `scope_url_states.parsed_200` only for that crawl population. Use the inventory for business coverage. |
| `no_path_with_inlinks` and `no_path_no_inlinks` | Fully parsed 200s missing a route, split by whether another parsed 200 links directly. Trace links within isolated groups. `discovered_via` describes discovery, `crawl_depth` may include technical links. |
| `direct_sources` and `reachable_direct_sources` | Distinct other source URLs linking directly, then the subset with a path. Multiple buttons from one page count once. `one_reachable_direct_source` warrants a dependency check. `reached_via_redirect_only` means a positive-depth destination has no reachable direct source. |
| `clicks` and `followed_clicks` | Shortest structural path and shortest path restricting hyperlinks to `links.followed=1`. The latter reflects local follow settings including page-level nofollow and overrides. `null` means no observed path in the respective graph. `no_followed_path` lists parsed 200s reachable only in the first. Routes longer than 12 transitions show the tail. |
| `linked_*`, `check_*` | Reachable sources directly link to a redirect, error, skipped or unparsed URL, or a reached 200 has an indexability reason. Follow chains to their end, inspect loop flags and verify directives. `indexability_status` records the first local reason. Check all applicable conditions. |
| `inventory` | Disjoint states for supplied unique keys. `reached` and `no_path` refer to fully parsed HTTP 200s. Other states such as `redirect`, `http_404`, `absent` and `outside_scope` remain separate. Use the links and status records to distinguish discovery from response. |

The `groups` overlap. Missing groups have zero matching rows. Do not sum groups as affected pages. Record the full scope and exceptions independently. Current raw HTML results cannot establish visibility, client-side navigation or search index membership.

## Trace the cause

Run one read-only SELECT with `linx sql --crawl ID --file report.sql --limit 50` or query the file directly. A fixed SQL `LIMIT 50` can hide the second source of a link even when the CLI reports `truncated=false`. When `truncated=true`, append `LIMIT -1 OFFSET 50` to the ordered query for the next batch. Set the offset to the total number of rows already read (50, 100, 150, …) and repeat on the same completed crawl until the result is complete. If you stop early, label the sample and leave absence and unique-source claims open. The separate `audit_links.py --limit` controls examples.

Find URL IDs with `SELECT id,url FROM urls WHERE in_scope=1 ORDER BY id` or a parameterized lookup. Replace `3` with the destination ID. Use `s.id` for outgoing links. A returned `http_next` is one hop only. Use `SELECT id,url,status_code,redirect_url_id,in_redirect_loop,skip_reason FROM urls WHERE id=3` for subsequent hops.

```sql
SELECT s.url AS source, t.url AS target, l.type, l.ordinal,
       l.element, l.declared_in, l.link_position, l.anchor_text,
       l.rel, l.followed, p.meta_robots_nofollow, p.x_robots_tag_nofollow,
       t.status_code, t.skip_reason, d.url AS http_next,
       q.indexability_status, q.canonical_url
FROM links l JOIN urls s ON s.id=l.source_url_id
JOIN urls t ON t.id=l.target_url_id
LEFT JOIN urls d ON d.id=t.redirect_url_id
LEFT JOIN pages p ON p.url_id=s.id
LEFT JOIN pages q ON q.url_id=t.id
WHERE t.id=3
ORDER BY s.id, l.ordinal
```

Compare `followed` for each occurrence with actual target requests. A link from a nofollow page can have `followed=0` while a second page leads to a 200 for the same target. Another link can have `followed=1` while robots.txt prevents the request. Count a shared GET once. Keep the two source decisions separate. Check the original link and selected item before treating two destinations as the same after parameter removal.

The trace includes all recorded link types. To count direct navigation sources, apply the hyperlink, scope and source filters below to the whole result before counting distinct source IDs per target. A canonical declaration or a self-link does not supply a route. To check whether each source is reachable from an entrance, use the graph.

To spot repeated placements, group by destination, estimated block and anchor. Follow up on a representative set of actual source pages. The same source can occur in multiple groups. Never sum `source_pages` across groups for a distinct source count.

```sql
SELECT t.id, t.url, l.link_position, l.anchor_text,
       count(*) AS occurrences, count(DISTINCT s.id) AS source_pages
FROM links l JOIN urls s ON s.id=l.source_url_id
JOIN urls t ON t.id=l.target_url_id
WHERE l.type='hyperlink' AND s.id<>t.id
  AND s.is_internal=1 AND s.in_scope=1 AND t.is_internal=1 AND t.in_scope=1
  AND s.status_code=200 AND s.parsed=1
GROUP BY t.id, t.url, l.link_position, l.anchor_text
ORDER BY source_pages DESC, occurrences DESC, t.id, l.link_position, l.anchor_text
```

`content` can be a menu without semantic wrappers. `anchor_text` can come from an image alt. Treat NULL as unavailable and an empty string as a reason to inspect the control. Check a representative source in raw HTML, the initial rendered DOM and after interaction. The database alone cannot show the wording around an anchor or its visual prominence.

## Does the visitor stay on the page?

Check the entrance, each intermediate page and the destination. For a 3xx, compare the raw `redirect_location` with the normalized `http_next`. A stripped parameter can change the selected item. For a 200, look for a timed transition or reload. Run this query on a complete rc1 file. Keep paths, parameters and header values private.

```sql
WITH routes AS (
  SELECT u.url, u.fetch_state, u.status_code, u.redirect_location, d.url AS http_next,
         u.in_redirect_loop, u.parsed, u.parse_error, u.body_truncated,
         p.url_id IS NOT NULL AS has_page, p.indexability_status,
         p.redirect_type, p.redirect_url, p.meta_refresh,
         CASE WHEN u.status_code IS NOT NULL AND json_valid(r.headers) THEN
           CASE WHEN json_type(r.headers)='array' THEN (
             SELECT CASE WHEN count(*)=count(pair)
                         THEN json_group_array(json_extract(pair,'$[1]'))
                              FILTER (WHERE lower(json_extract(pair,'$[0]'))='refresh') END
             FROM (
               SELECT CASE WHEN h.type='array' THEN
                        CASE WHEN json_array_length(h.value)=2
                              AND json_type(h.value,'$[0]')='text'
                              AND json_type(h.value,'$[1]')='text' THEN h.value END
                      END AS pair
               FROM json_each(r.headers) h
               ORDER BY h.key
             )
           ) END
         END AS refresh_headers,
         (SELECT json_group_array(json_object('type',kind,'ordinal',pos,'url',target))
          FROM (
            SELECT l.type AS kind, l.ordinal AS pos, t.url AS target
            FROM links l LEFT JOIN urls t ON t.id=l.target_url_id
            WHERE l.source_url_id=u.id AND l.type IN ('http_refresh','meta_refresh')
            ORDER BY l.ordinal
          )) AS refresh_links
  FROM urls u LEFT JOIN urls d ON d.id=u.redirect_url_id
  LEFT JOIN pages p ON p.url_id=u.id
  LEFT JOIN response_headers r ON r.url_id=u.id
  WHERE u.is_internal=1
)
SELECT routes.*,
       CASE WHEN refresh_headers<>'[]' OR refresh_links<>'[]' OR meta_refresh IS NOT NULL
                  OR redirect_type IN ('http_refresh','meta_refresh') THEN 'review'
            WHEN refresh_headers IS NULL OR status_code IS NOT 200 OR fetch_state IS NOT 'fetched'
                  OR parsed IS NOT 1 OR has_page=0 OR parse_error IS NOT NULL
                  OR body_truncated IS NOT 0 THEN 'unknown'
            ELSE 'not_recorded' END AS refresh_check
FROM routes ORDER BY url
```

- `review` means a saved field, link or Page warrants inspection. Compare the ordered HTTP fields with the original HTML, including repeated declarations. An interval without a destination can reload the same URL. Even an invalid field can appear here.
- `unknown` means this row lacks a complete 200 observation. Follow HTTP redirects separately. If a column is missing, obtain a compatible copy or inspect the original responses.
- `not_recorded` means these fields contain no indication on a parsed 200. Check the original HTML for a `<noscript>` fallback and test with scripting disabled when relevant. Scripts and user actions can also cause navigation.

The Page can store a selected target. A blank first meta declaration can leave this target empty even when a later declaration produced a link. A `noindex` reason can coexist with a redirect. In a local test the header named one destination after a second, the HTML named another immediately, and the browser requested the second URL. Check actual requests, elapsed time and the intended action. Stop after a repeated step. Keep automatic transitions out of hyperlink counts.
