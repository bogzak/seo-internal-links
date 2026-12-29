# Use a crawl from another tool

Start from its headers and a sample row. Keep the original export. Map its meanings to the two tables below only when supported by the evidence. A link list alone can show a reference. A list of pages alone can show responses. Neither alone establishes the full path to a working page. With a mockup, write the intended route and acceptance test directly.

## Prepare two tables

Use comma-separated UTF-8 `.csv` or tab-separated UTF-8 `.tsv` with headers, standard double quoting and exact absolute HTTP(S) addresses. Only include the intended internal scope. Preserve a mapping if you resolve relative URLs, remove fragments or reconcile variants. Do not mix crawls. Do not supply credentials. Explicitly document any excluded paths.

**Pages.** One row per requested URL. Map the original address, own HTTP response, whether HTML was successfully parsed, and the next Location. Do not substitute the end of a multi-hop chain. A blank status means untested. Use `1` only for a fully parsed HTML 200. For unsupported sources or partial extraction, retain the coverage limitation and do not infer missing paths from those sources. A redirect leaving the scope has no in-scope destination.

For a reproducible example, save this table as `pages.csv`. The store has a new sale section and a discounted boot. Both pages must be reachable from the store entrance.

```csv
url,status,parsed,redirect_to
https://shop.example/,200,1,
https://shop.example/old,301,0,https://shop.example/boots
https://shop.example/boots,200,1,
https://shop.example/sale,200,1,
https://shop.example/sale/boot,200,1,
```

**Links.** Use the page containing the link as source and the actual href destination as target. For an incoming-links export check direction against a known pair. Include hyperlinks only from parsed 200s. Preserve duplicate instances for separate placement analysis. Map confirmed non-navigation records to `other` or omit them. If type is unknown, isolate those records and qualify the result.

Save the second table as `links.csv`. In this example the home page has a metadata reference to the sale section.

```csv
source,target,type
https://shop.example/,https://shop.example/old,hyperlink
https://shop.example/,https://shop.example/sale,other
https://shop.example/sale,https://shop.example/sale/boot,hyperlink
https://shop.example/sale/boot,https://shop.example/sale,hyperlink
```

## Check the result

Run the [analyzer](../scripts/audit_links.py) from the skill folder. No crawler installation is required.

```sh
python3 -I -B scripts/audit_links.py --pages pages.csv --links links.csv --entry https://shop.example/
```

The store entrance reaches `/boots` in one click through `/old`. The two sale pages link to each other. Both have an incoming link, yet neither has a path from the entrance. The metadata reference does not create one. Expect `groups.no_path_with_inlinks.total` to equal 2.

## Test one change

Suppose the sale is public and the home page has a promotion slot. Test a single “Shop the sale” link to the sale listing.

```sh
python3 -I -B scripts/audit_links.py --pages pages.csv --links links.csv --entry https://shop.example/ --add-edge https://shop.example/ https://shop.example/sale --details
```

Use `--details` only for private review or synthetic input. Without it, the default summary omits URLs. Check `simulation.gains.gained_parsed_200`. Two pages gain a path. The listing is one click away and the product is two. The original counts remain visible. If the promotion has expired, review the intended targets before adding the link. After a real change, repeat the crawl and confirm both routes on the rendered site.

## Limits

Unlisted hyperlink or redirect destinations have status `not_checked`. An inventory key absent from all recorded pages and navigation targets is `absent`. Robots flags, crawler follow policy, JavaScript visibility and search index status cannot be derived from these tables. Use [reachability](reachability.md) for target lists, section comparisons and simulations.
