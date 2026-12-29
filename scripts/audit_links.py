"""Audit one OpenLinx SQLite crawl or a pair of normalized CSV/TSV tables offline."""

import argparse
import csv
import json
import sqlite3
from collections import Counter, defaultdict, deque
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit


REDIRECTS = {301, 302, 303, 307, 308}


def url_key(text):
    """Match the crawler's stored address exactly, without silently merging URLs."""
    try:
        url = urlsplit(text)
        host = url.hostname
        if (url.scheme in ("http", "https") and host and url.username is None
                and url.port != 0 and not url.netloc.endswith(":") and not host.startswith(".")
                and ".." not in host and "%" not in host and "#" not in text
                and all(c.isprintable() and not c.isspace() and c != "\\" for c in text)):
            return text
    except ValueError:
        pass  # urlsplit and port exceptions can include private input.
    raise ValueError("use absolute HTTP(S) URL keys without credentials, spaces or fragments")


def read_inventory(path, label="inventory"):
    if path is None:
        return None
    with path.open(encoding="utf-8-sig") as file:
        result = set()
        for number, line in enumerate(file, 1):
            if line.strip():
                try:
                    result.add(url_key(line.strip()))
                except ValueError as exc:
                    raise ValueError(f"{label} line {number}: {exc}") from exc
    if not result:
        raise ValueError(f"{label} has no URLs")
    return result


def page_state(row):
    if row["fetch_state"] != "fetched":
        return row["skip_reason"] or row["fetch_state"]
    if row["status_code"] in REDIRECTS:
        return "redirect_loop" if row["in_redirect_loop"] else "redirect"
    if row["status_code"] != 200:
        return f"http_{row['status_code']}"
    if row["body_truncated"] or row["parse_error"]:
        return "partial_parse"
    if not row["parsed"]:
        return "not_parsed"
    return "parsed_200"


def traverse(entries, edges, redirects, followed_only=False, within=None):
    """0–1 BFS. Zero-cost redirects go to the front, hyperlinks to the back."""
    distance = dict.fromkeys(entries, 0)
    parent = {}
    pending = deque(entries)
    done = set()
    while pending:
        source = pending.popleft()
        if source in done:
            continue
        done.add(source)
        depth = distance[source]
        target = redirects.get(source)
        if target is not None and within is not None and target not in within:
            target = None
        if target is not None and (target not in distance or distance[target] > depth):
            distance[target] = depth
            parent[target] = (source, "redirect")
            pending.appendleft(target)
        for target, followed in edges.get(source, {}).items():
            if within is not None and target not in within:
                continue
            if followed_only and not followed:
                continue
            if target not in distance or distance[target] > depth + 1:
                distance[target] = depth + 1
                parent[target] = (source, "hyperlink")
                pending.append(target)
    return distance, parent


def path_to(target, parent, rows, proposed=None):
    path = []
    while target in parent and len(path) < 12:
        source, via = parent[target]
        if proposed and (source, target) in proposed:
            via = "proposed_hyperlink"
        path.append([via, rows[target]["url"]])
        target = source
    path.append(["earlier_steps_omitted" if target in parent else "entry", rows[target]["url"]])
    return path[::-1]


def loop_members(redirects):
    """Find cycle members in linear time, excluding URLs that only lead to a cycle."""
    visited = set()
    members = set()
    for node in redirects:
        if node in visited:
            continue
        path = {}
        while node in redirects and node not in visited and node not in path:
            path[node] = len(path)
            node = redirects[node]
        if node in path:
            members.update(list(path)[path[node]:])
        visited.update(path)
    return members


def entry_report(start, rows, states, redirects):
    seen = set()
    current = start
    while current in redirects and current not in seen:
        seen.add(current)
        current = redirects[current]
    terminal_state = "redirect_loop" if current in seen else states[current]
    if terminal_state == "redirect":
        terminal_state = "redirect_unresolved"
    return {"url": rows[start]["url"], "state": states[start],
            "terminal_url": rows[current]["url"], "terminal_state": terminal_state}


def edited_edges(edges, ids, states, omit, add):
    """Copy only edited source lists. Traversal and source counts must see the same graph."""
    removed = {(ids.get(s), ids.get(t)) for s, t in omit or ()}
    if any(t not in edges.get(s, {}) for s, t in removed):
        raise ValueError("each --omit-edge must match an observed in-scope hyperlink pair")
    proposed = {}
    for src_url, dst_url in add or ():
        source, target = ids.get(src_url), ids.get(dst_url)
        if states.get(source) != "parsed_200" or states.get(target) != "parsed_200":
            raise ValueError("--add-edge requires two fully parsed, in-scope HTTP 200 URLs")
        if source == target or target in edges.get(source, {}):
            raise ValueError("--add-edge must be a new hyperlink between different URLs")
        proposed[source, target] = True
    modified = edges.copy()
    for source in {s for s, _ in removed} | {s for s, _ in proposed}:
        modified[source] = edges.get(source, {}).copy()
    for source, target in removed:
        del modified[source][target]
    for source, target in proposed:
        modified[source][target] = True
    return modified, removed, proposed


def path_change(before, after):
    if before is None:
        return "gained" if after is not None else "no_path"
    if after is None:
        return "lost"
    if after == before:
        return "same_depth"
    return "longer" if after > before else "shorter"


def source_counts(edges, reachable=None):
    return Counter(t for s, targets in edges.items()
                   if reachable is None or s in reachable for t in targets)


def table(path, label, required):
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, delimiter=delimiter, strict=True)
        fields = reader.fieldnames or []
        if len(set(fields)) != len(fields) or not set(required) <= set(fields):
            raise ValueError(f"{label}: expected unique columns including {', '.join(required)}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{label} line {reader.line_num}: wrong column count")
            yield reader.line_num, row


def export_row(url, code=None, parsed=False, redirect=None):
    return dict(url=url, status_code=code, parsed=parsed, redirect_url_id=redirect,
                fetch_state="fetched" if code else "not_checked", skip_reason=None,
                in_redirect_loop=False, body_truncated=False, parse_error=None,
                discovered_via=None, crawl_depth=None, indexability=None,
                indexability_status=None, blocked_by_robots_txt=None)


def audit_tables(pages, links, entries, inventory, limit, omit, add, within):
    # URL keys are also node IDs. The input pair defines the chosen internal scope.
    rows = {}
    for line, item in table(pages, "pages table", ("url", "status", "parsed", "redirect_to")):
        url = url_key(item["url"])
        if url in rows:
            raise ValueError(f"pages table line {line}: duplicate URL")
        status = item["status"]
        if status and not (len(status) == 3 and status.isascii() and status.isdigit()
                           and 100 <= int(status) <= 599):
            raise ValueError(f"pages table line {line}: invalid HTTP status")
        code = int(status) if status else None
        if item["parsed"] not in ("0", "1") or (item["parsed"] == "1" and code != 200):
            raise ValueError(f"pages table line {line}: parsed must be 0 or 1 for a parsed 200")
        redirect = url_key(item["redirect_to"]) if item["redirect_to"] else None
        if redirect and code not in REDIRECTS:
            raise ValueError(f"pages table line {line}: unexpected redirect destination")
        rows[url] = export_row(url, code, item["parsed"] == "1", redirect)
    if not rows:
        raise ValueError("pages table has no responses")
    for url in sorted({r["redirect_url_id"] for r in rows.values()} - {None}):
        if url not in rows:
            rows[url] = export_row(url)

    edges = defaultdict(dict)
    for line, item in table(links, "links table", ("source", "target", "type")):
        if item["type"] == "other":
            continue
        if item["type"] != "hyperlink":
            raise ValueError(f"links table line {line}: use hyperlink or other")
        source, target = url_key(item["source"]), url_key(item["target"])
        if source not in rows or not rows[source]["parsed"]:
            raise ValueError(f"links table line {line}: source must be a parsed 200 in pages")
        if target not in rows:
            rows[target] = export_row(target)
        if source != target:
            edges[source][target] = None
    coverage = {"internal_in_scope": dict(Counter(r["fetch_state"] for r in rows.values()))}
    crawl = {"source": "tables", "state": "unknown", "scope_mode": "provided"}
    return analyze(rows, edges, crawl, coverage, entries, inventory, limit, omit, add, within)


def audit(db, entries, inventory, limit, omit, add=None, within=None):
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("BEGIN")
    meta, = db.execute("""
        SELECT id, tool_version, schema_version, started_at, completed_at, crawl_mode, section_crawl, scope,
               state, stop_reason, warnings FROM crawl
    """)
    if meta["schema_version"] != 1:
        raise ValueError("unsupported schema version; check the current OpenLinx schema")
    scope = json.loads(meta["scope"])
    crawl = {key: meta[key] for key in meta.keys() if key not in ("scope", "warnings")}
    crawl.update(scope_mode=scope["mode"], host_count=len(scope["hosts"]),
                 has_filters=any(scope.get(k) for k in ("folder", "include", "exclude")),
                 warning_count=len(json.loads(meta["warnings"] or "[]")))
    coverage = {"internal_in_scope": {}, "internal_outside_scope": {}, "external": {}}
    for internal, in_scope, state, count in db.execute("""
        SELECT is_internal, in_scope, fetch_state, count(*)
        FROM urls GROUP BY is_internal, in_scope, fetch_state ORDER BY fetch_state
    """):
        key = "internal_in_scope" if in_scope else "internal_outside_scope"
        bucket = coverage[key if internal else "external"]
        bucket[state] = bucket.get(state, 0) + count
    rows = {r["id"]: r for r in db.execute("""
        SELECT u.id, u.url, u.discovered_via, u.crawl_depth, u.fetch_state, u.skip_reason,
               u.status_code, u.parsed, u.parse_error, u.body_truncated, u.in_redirect_loop,
               u.redirect_url_id, u.blocked_by_robots_txt, p.indexability, p.indexability_status
        FROM urls AS u LEFT JOIN pages AS p ON p.url_id = u.id
        WHERE u.is_internal = 1 AND u.in_scope = 1 ORDER BY u.id
    """)}
    edges = defaultdict(dict)
    for source, target, followed in db.execute("""
        SELECT source_url_id, target_url_id, followed
        FROM links WHERE type = 'hyperlink' AND source_url_id <> target_url_id
    """):
        if source not in rows or target not in rows:
            continue
        r = rows[source]
        if r["status_code"] == 200 and r["parsed"]:
            links = edges[source]
            links[target] = bool(followed) or links.get(target, False)
    return analyze(rows, edges, crawl, coverage, entries, inventory, limit, omit, add, within, db)


def analyze(rows, edges, crawl, coverage, entries, inventory, limit, omit, add, within, db=None):
    ids = {row["url"]: i for i, row in rows.items()}
    if not entries:
        entries = [r["url"] for r in rows.values() if r["discovered_via"] == "seed"]
        if len(entries) != 1:
            raise ValueError("no single in-scope seed; supply explicit --entry URLs")
    if any(url not in ids for url in entries):
        raise ValueError("entry not in scope or absent; match urls.url exactly")
    starts = list(dict.fromkeys(ids[url] for url in entries))
    states = {i: page_state(r) for i, r in rows.items()}
    redirects = {i: r["redirect_url_id"] for i, r in rows.items()
                 if r["status_code"] in REDIRECTS and r["redirect_url_id"] in rows}
    for node in loop_members(redirects):
        states[node] = "redirect_loop"
    entry_info = [entry_report(i, rows, states, redirects) for i in starts]
    usable = all(e["terminal_state"] == "parsed_200" for e in entry_info)
    if not usable and (omit or add or within):
        raise ValueError("check entry terminal states before simulating or restricting paths")
    incoming = source_counts(edges)

    depth, parent = traverse(starts, edges, redirects)
    policy = traverse(starts, edges, redirects, followed_only=True)[0] if db is not None else None
    restriction = None
    if within is not None:
        allowed = {ids[url] for url in within if url in ids}
        if not set(starts) <= allowed:
            raise ValueError("--within must include all entry URLs")
        for start in starts:
            while start in redirects:  # Entry checks above exclude cycles.
                start = redirects[start]
                if start not in allowed:
                    raise ValueError("--within must include the complete entry redirect chain")
        restricted, _ = traverse(starts, edges, redirects, within=allowed)
        restriction = {"listed": len(within), "matched": len(allowed),
                       "reached_parsed_200": 0, "groups": {},
                       "inventory_parsed_200": Counter() if inventory is not None else None}
    simulation = None
    if omit or add:
        modified, removed, proposed = edited_edges(edges, ids, states, omit, add)
        simulated, sim_parent = traverse(starts, modified, redirects)
        simulation = {"removed_count": len(removed), "added_count": len(proposed),
                      "losses": {}, "gains": {}, "depth_changes": {},
                      "inventory_paths": {} if inventory is not None else None,
                      "inventory_clicks": None}
        if limit:
            simulation.update(removed_pairs=omit or [], added_pairs=add or [])
            sim_incoming = source_counts(modified)
            sim_live = source_counts(modified, simulated)
    live_sources = source_counts(edges, depth)
    redirect_targets = {t for s, t in redirects.items() if s in depth}
    groups = {}
    checks = {}

    def record(bucket, key, i=None, url=None, *, compare=False):
        section = bucket.setdefault(key, {"total": 0, "examples": []})
        section["total"] += 1
        if len(section["examples"]) >= limit:
            return
        if i is None:
            section["examples"].append({"url": url})
            return
        row = rows[i]
        example = {k: row[k] for k in ("url", "status_code", "discovered_via", "crawl_depth",
                                       "indexability", "indexability_status", "parse_error")}
        example.update(state=states[i], direct_sources=incoming[i],
                       reachable_direct_sources=live_sources[i], clicks=depth.get(i),
                       followed_clicks=policy.get(i) if policy is not None else None)
        if i in depth:
            example["route"] = path_to(i, parent, rows)
        if restriction:
            example["within_set"] = i in allowed
            example["within_clicks"] = restricted.get(i)
        if compare:
            example.update(simulated_clicks=simulated.get(i),
                           simulated_direct_sources=sim_incoming[i],
                           simulated_reachable_direct_sources=sim_live[i])
            if i in simulated:
                example["simulated_route"] = path_to(i, sim_parent, rows, proposed)
        if i in redirects:
            example["redirect_to"] = rows[redirects[i]]["url"]
        section["examples"].append(example)

    histogram = Counter()
    for i, state in states.items():
        if state != "parsed_200":
            if live_sources[i]:
                record(groups, "linked_" + state, i)
            if state == "redirect_loop" and i in depth:
                record(groups, "redirect_loop", i)
            elif i in redirect_targets and i not in redirects:
                outcome = "unresolved" if state == "redirect" else state
                record(groups, "via_redirect_" + outcome, i)
            continue
        if simulation:
            change = path_change(depth.get(i), simulated.get(i))
            if change in ("lost", "gained"):
                category = "losses" if change == "lost" else "gains"
                record(simulation[category], change + "_parsed_200", i, compare=True)
                if inventory and rows[i]["url"] in inventory:
                    record(simulation[category], change + "_inventory_parsed_200", i, compare=True)
            elif change in ("longer", "shorter"):
                record(simulation["depth_changes"], change + "_parsed_200", i, compare=True)
        if restriction and inventory and rows[i]["url"] in inventory:
            if i not in allowed:
                status = "outside_set"
            elif i not in depth:
                status = "no_path"
            else:
                status = "reached" if i in restricted else "requires_exit"
            restriction["inventory_parsed_200"][status] += 1
        if i not in depth:
            if not usable:
                record(groups, "unverified_entry", i)
            else:
                record(groups, "no_path_with_inlinks" if incoming[i] else "no_path_no_inlinks", i)
            continue
        histogram[depth[i]] += 1
        if restriction and i in allowed:
            if i in restricted:
                restriction["reached_parsed_200"] += 1
            else:
                record(restriction["groups"], "requires_exit", i)
                if inventory and rows[i]["url"] in inventory:
                    record(restriction["groups"], "inventory_requires_exit", i)
        if depth[i] > 0 and live_sources[i] == 1:
            record(groups, "one_reachable_direct_source", i)
        if depth[i] > 0 and not live_sources[i]:
            record(groups, "reached_via_redirect_only", i)
        if policy is not None and i not in policy:
            record(groups, "no_followed_path", i)
        if rows[i]["indexability_status"]:
            record(groups, "check_" + rows[i]["indexability_status"], i)

    def inventory_clicks(distances):
        counts = Counter(distances[i] for i in distances
                         if states[i] == "parsed_200" and rows[i]["url"] in inventory)
        return dict(sorted(counts.items()))

    if inventory is not None:
        if restriction:
            restriction["inventory_clicks"] = inventory_clicks(restricted)
        if simulation:
            simulation["inventory_clicks"] = inventory_clicks(simulated)
        for url in sorted(inventory):
            i = ids.get(url)
            if i is None:
                found = (db.execute("SELECT is_internal FROM urls WHERE url = ?", (url,)).fetchone()
                         if db is not None else None)
                key = "absent" if found is None else ("outside_scope" if found[0] else "external")
            elif states[i] != "parsed_200":
                key = states[i]
            elif i not in depth and not usable:
                key = "unverified_entry"
            else:
                key = "reached" if i in depth else "no_path"
            record(checks, key, i, url)
            if simulation and i is not None:
                change = path_change(depth.get(i), simulated.get(i))
                record(simulation["inventory_paths"], change, i, compare=True)

    return {
        "crawl": crawl,
        "fetch_counts": coverage,
        "entries": entry_info if limit else [
            {"state": e["state"], "terminal_state": e["terminal_state"]} for e in entry_info],
        "entry_responses_parsed": usable,
        "scope_url_states": dict(sorted(Counter(states.values()).items())),
        "robots_flagged": (sum(bool(r["blocked_by_robots_txt"]) for r in rows.values())
                           if db is not None else None),
        "reached_parsed_200": sum(histogram.values()),
        "clicks_to_parsed_200": dict(sorted(histogram.items())),
        "inventory_clicks": inventory_clicks(depth) if inventory is not None else None,
        "groups": groups,
        "inventory": checks if inventory is not None else None,
        "simulation": simulation,
        "within": restriction,
    }


def url_argument(text):
    # Prevent argparse from echoing a private URL or credentials on validation errors.
    try:
        return url_key(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None


def example_limit(text):
    try:
        return int(text)
    except ValueError:
        raise argparse.ArgumentTypeError("expected a non-negative integer") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("crawl", nargs="?", type=Path, help="OpenLinx crawl SQLite (schema 1)")
    parser.add_argument("--pages", type=Path, help="CSV/TSV with url,status,parsed,redirect_to")
    parser.add_argument("--links", type=Path, help="CSV/TSV with source,target,type")
    parser.add_argument("--entry", action="append", type=url_argument, help="exact entry URL, repeatable")
    parser.add_argument("--inventory", type=Path, help="UTF-8 file of exact urls.url keys, one per line")
    parser.add_argument("--within", type=Path, help="compare paths staying inside this URL list")
    parser.add_argument("--omit-edge", nargs=2, metavar=("FROM", "TO"), type=url_argument, action="append",
                        help="simulate removing all hyperlinks of a URL pair, repeatable")
    parser.add_argument("--add-edge", nargs=2, metavar=("FROM", "TO"), type=url_argument, action="append",
                        help="simulate a new hyperlink between parsed 200 pages, repeatable")
    parser.add_argument("--details", action="store_true", help="include private URLs and up to 5 examples per group")
    parser.add_argument("--limit", type=example_limit, help="explicit example count per group, 0 hides URLs")
    args = parser.parse_args()
    if args.limit is None:
        args.limit = 5 if args.details else 0
    if args.limit < 0:
        parser.error("--limit must be non-negative")
    if args.crawl:
        if args.pages or args.links:
            parser.error("choose a single crawl or a pair of tables")
    elif not (args.pages and args.links and args.entry):
        parser.error("provide a crawl or --pages, --links and --entry together")
    try:
        inventory = read_inventory(args.inventory)
        within = read_inventory(args.within, "within")
        options = (args.entry, inventory, args.limit, args.omit_edge, args.add_edge, within)
        if args.crawl:
            uri = args.crawl.resolve(strict=True).as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as db:
                report = audit(db, *options)
        else:
            report = audit_tables(args.pages, args.links, *options)
    except (OSError, UnicodeError, sqlite3.Error):
        parser.error("cannot read the local crawl or UTF-8 input files")
    except (csv.Error, KeyError, TypeError, ValueError) as exc:
        parser.error(f"check the input and crawl schema: {exc}")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
