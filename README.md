# SEO Internal Links

**Which pages can a visitor actually reach?** This Agent Skill audits internal links for Google and Yandex, tests proposed navigation changes and turns the findings into fixes a developer can verify. Start with a mockup, a crawler export or a saved [OpenLinx crawl](https://github.com/openlinx/openlinx/blob/main/docs/quickstart.md).

[Try the example](#try-the-example) · [Install](#install) · [More cases](examples/english.md) · [Sources](references/search-guidance.md) · [Browse all SEO skills for Google and Yandex](https://github.com/bogzak/seo-skills)

## A missed sale

A shop has a sale listing and a discounted boot. Each page links to the other. The home page mentions the sale in metadata, but customers have no link to follow.

| What the audit checks | Current site | Add “Shop the sale” on Home |
|---|---|---|
| Home → Boots, through an old URL that redirects | 1 click | 1 click |
| Home → Sale | No path | 1 click |
| Home → Sale → Discounted boot | No path | 2 clicks |

**Both sale pages have an incoming link.** A report limited to pages with zero incoming links would miss the isolated pair. One link to the listing gives customers a path to both pages. First confirm that the promotion is still active. After the change, check the control on a phone and repeat the crawl.

## Try the example

Download or clone this folder. From its root, run the following command with Python 3.10 or later. It reads two small synthetic tables and prints JSON. It runs offline with the Python standard library.

```sh
python3 -I -B scripts/audit_links.py --pages examples/pages.csv --links examples/links.csv --entry https://shop.example/ --add-edge https://shop.example/ https://shop.example/sale --details
```

Look for `groups.no_path_with_inlinks.total` and `simulation.gains.gained_parsed_200.total`. Both should be **2**. The first is the current count of unreachable pages with incoming links. The second counts pages that would gain a path. Inspect `simulated_route` for each new path. This sample requests URLs using `--details`. Omit this option for a summary. Keep commands and reports containing private addresses local. No site or input file changes.

With an agent, attach [pages.csv](examples/pages.csv) and [links.csv](examples/links.csv) and ask the same question in plain language.

> From https://shop.example/ can buyers reach both sale pages? Explain why an incoming-link count might miss the problem. Test adding one link and write an acceptance test for the developer.

## Install

Review the [skill instructions](SKILL.md). From your project directory, run the [skills CLI](https://github.com/vercel-labs/skills) for the agents you use.

```sh
npx skills add bogzak/seo-internal-links --project --agent codex --agent claude-code
npx skills list --project
```

Open a new session. Use `$seo-internal-links` in Codex or `/seo-internal-links` in Claude Code.

For a specific version, open the [releases](https://github.com/bogzak/seo-internal-links/releases), download `seo-internal-links.zip` and verify it against `SHA256SUMS`. Extract the ZIP into an empty folder. Place the entire `seo-internal-links` folder in `.agents/skills/` for Codex or `.claude/skills/` for Claude Code.

For a manual update, save your edits outside the skills directory. Move the previous skill folder out of that directory before installing the new one. Extracting over an old copy can leave retired files in place.

If you extracted the folder next to your project, you can also install it from there.

```sh
npx skills add ../seo-internal-links --project --agent codex --agent claude-code
```

Review the [optional analyzer](scripts/audit_links.py) before running it on your own data.

To use instructions in a chat, attach the single Markdown edition. It includes the examples and field mapping. Calculations with the Python script require the folder. Keep private URLs, customer data and credentials out of shared files.

## Choose a task

| What you have | What to ask | What to expect |
|---|---|---|
| Catalog mockup | “We have a Load more button. How should the next page work?” | [A template requirement](references/placements.md) with a fallback and a last-page test |
| Two crawler exports, pages and links | “Which products can only be reached by leaving this category?” | [Field mapping](references/exports.md), paths, coverage limitations and a proposed fix |
| Published URL list and a crawl | “Which products disappear or take more clicks if we remove this menu entry?” | [Compare paths and direct sources](references/reachability.md#test-a-proposed-navigation-change) for the same targets, including those still reachable. An inventory alone cannot establish a path |
| OpenLinx SQLite, schema 1 | “Which pages point to this 404? Is it a normal link or a language annotation?” | [A read-only lookup](references/openlinx.md) of source, block, link type and response |

Provide the intended entrance, target audience, search engine and any exceptions you know. For a section-only test, list the allowed intermediate pages separately from the target products. A link counts as one click and an HTTP redirect adds zero. These are structural distances. Search index membership, actual clicks and visibility after JavaScript runs require separate evidence.

The skill responds in your language and keeps proposed labels in the page language. For standalone copywriting see [SEO Text Factors](https://github.com/bogzak/seo-text-factors). For decisions involving visitor safety, money or other high stakes see [YMYL Site Audit](https://github.com/bogzak/ymyl-site-audit).

[Change history](CHANGELOG.md) · [MIT license](LICENSE)
