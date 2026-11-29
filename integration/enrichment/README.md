# Registry enrichment (prototype)

The Committee list has no ISSN, language or website column (`docs/REPORT.md` section 2.6). This module adds them for the IT/CS subset from the journal's own OJS OAI-PMH endpoint (`Identify`, first `ListRecords` page in `oai_dc`). Every value keeps its source: URL, fetch time, SHA-256 of the response.

Status: one of 15 journals has a verified endpoint (Scientific Journal of Astana IT University, file no. 85). The others are listed in `journals.json` with `oai_base: null` until their sites are checked (task DIP-36). Not every journal runs OJS.

## Run
```
npm ci
npm test
npm run enrich -- --only 85        # or without --only for all journals with an endpoint
```
Output: `out/enrichment.json` (git-ignored); request log: `logs/http_requests.jsonl`.

## Rules
- One request at a time, at least 3 s between requests, 35 s timeout, 2 retries.
- ISSN is normalised and the check digit verified; invalid values are dropped with a warning.
- Print and electronic ISSN are not distinguished by OAI, so `issn_roles` is `unknown` until checked by hand.
- The OAI admin e-mail is not stored.
- The output is not the import contract (`registry-import.schema.json`, DIP-6). Merging into the import JSON belongs to DIP-11.
