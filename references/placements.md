# Choose where to add or change an internal link

**ID** · `internal-links.placements`

**Use for** · linking plans, catalog and language navigation, template changes and retests.

**Output** · a short list of fixes grouped by the control, page or template that owns the link.

**Basis** · [Google links](https://developers.google.com/search/docs/crawling-indexing/links-crawlable#internal-links), [Google e-commerce navigation](https://developers.google.com/search/docs/specialty/ecommerce/help-google-understand-your-ecommerce-site-structure), [Yandex site structure](https://yandex.ru/support/webmaster/ru/recommendations/site-structure), checked 2026-12-27. The comparisons below are diagnostic choices. Use [search guidance](search-guidance.md) for engine-specific conditions.

## 1. Define the expected route

Record the starting point, the visitor's immediate task and the set of destinations that should serve that audience. Use the publication list as of the crawl date. Check availability, language, variants, pagination, intended exclusions and retired items. Separate URLs published later and pages without a corresponding translation. A sitemap can also have been the crawl seed. In that case disclose the shared source.

Ask two distinct questions. Can the destination be reached anywhere in the observed graph? Can it be reached through the intended experience? A shopper may reach a product via an article but have no path through the product list. A legal notice may lead into another language without offering a useful language switcher.

List the allowed intermediate pages separately from the destinations. Check the first step leaving the section. A detour is necessary only when **no** path remains inside a correctly defined set. For audit data use [reachability](reachability.md).

## 2. Compare candidate sources

Start with the first missing transition. Prefer a single parent link that restores a needed branch, then consider more specific links for priority tasks. Choose a placement by the task it solves.

| Visitor need | Candidate | Check before proposing |
|---|---|---|
| Browse more items | Next-page control or stable category listing | Does the next portion contain different items? Can it open directly with the right filters? Ensure the final portion terminates. |
| Find a particular item | Appropriate category, related model or replacement block | Does the listing intentionally hide unavailable or restricted items? Does the selected variant persist? |
| Switch language | Link from a matching page in the language selector | Verify a genuine counterpart. A form may already work for visitors. Inspect the menu while closed and open on mobile, the anchor href and the result of the action. Keep preferences and fallback behavior. |
| Act on an explanation | Relevant sentence, comparison table or next step in a guide | Check the promise against the actual destination. Omit a link if the task is already complete or the destination is for a different audience. |

Read the existing source, existing labels and final page. If a link is hidden, mislabeled or points through an old address, consider fixing the existing control first. Test a typical page, a boundary case and a page that should not receive the link. Mark placement as proposed if only the crawl is available.

## 3. Estimate and verify

- Run each candidate separately, then the combined change. Report gains among priority destinations alongside all gains. Overlapping gains count once. Simulate removal of the obsolete pair as well when testing a replacement. A change that shortens an existing route may yield zero new destinations.
- Example for a collection with another portion. Adding `/shoes → /shoes/2` can also expose `/sandals` when page two links to it. Adding only `/shoes → /sandals` could leave subsequent items hidden. Check both models against the inventory and the task of browsing the whole collection.
- Report source and block, current state, proposed anchor and exact destination, condition and exception, evidence, uncertainty, owner and test. Give the shortest observed or proposed path. Keep simulations separate from measured results.
- Retest the same URL cohort from the same start. Account separately for new and withdrawn items. Verify the destination after interaction, page content, selected variant and recovery path on representative devices. Use a fresh crawl to confirm gains.

## Controls

A closed pair needs an entrance when the group serves the chosen audience. Two independent regional entrances may already meet the brief. If an entry was queued, a page was published after the snapshot, or an archive lacks responses for the next portions, document that limitation before recommending a change.
