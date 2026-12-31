# Changelog

## 1.0.0-rc.10

- Compare crawl coverage and routes through shared pages before reporting lost links.
- Check each placement against its page block and exact destination. Before restoring a shortcut, confirm that readers still need it and that its fragment reaches the intended section.

## 1.0.0-rc.9

- Trace the original Location, the recorded target and browser navigation separately. Check a 200 response for a timed redirect or reload before closing a broken route.
- Add a read-only OpenLinx query for ordered Refresh fields, recorded links and Page data.

## 1.0.0-rc.8

- Separate the follow decision on each link from requests to a shared or robots-blocked target. Compare the selected item before combining normalized links.
- Explain how to replace a manual installation without retaining files from older versions.

## 1.0.0-rc.7

- Compare click depth and direct sources before and after a link edit, even when every product retains a path.
- Show routes to matched inventory URLs with partial, failed or unknown responses separately from fully parsed 200s. The default summary still hides URLs.

## 1.0.0-rc.6

- Check for more link placements with the OpenLinx row limit. Read successive batches before counting distinct sources or reporting a missing link.

## 1.0.0-rc.5

- Ship the instructions, examples and agent prompts in English. Use the repository or a versioned download to install the skill.

## 1.0.0-rc.4

- Require full option names. Identify invalid tables by role and row. Keep file names and invalid example limits out of validation messages.

## 1.0.0-rc.3

### Changed

- Hide URL examples, entry addresses and simulated pairs by default. Request routes with `--details` or a positive `--limit`.

## 1.0.0-rc.2

### Changed

- Reject malformed host and port keys before calculating paths. Add a read-only placement query for repeated links, blank labels including linked images, and redirects. Distinguish placement counts from unique routes.
- Choose search engines from the requested market and page language independently of the conversation language.

## 1.0.0-rc.1

### Added

- Audit the shortest path from a chosen entrance and repeat the calculation inside a section or language.
- Identify isolated groups even when each page has an incoming link. Keep untested destinations separate from missing routes.
- Test proposed links and removals against a list of priority URLs without changing the site.
- Use normalized CSV or TSV tables or a saved OpenLinx schema 1 crawl with the same offline Python analyzer.
- Plan menus, pagination and contextual links from a mockup. Work through the cases and a runnable shop example.
