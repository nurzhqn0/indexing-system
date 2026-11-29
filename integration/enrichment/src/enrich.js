#!/usr/bin/env node
// Enrich the IT/CS subset with ISSN, languages and website taken from each journal's OJS OAI-PMH endpoint.
// Every value carries its source (url, time, content hash). Output is a separate enrichment file,
// not the import contract (registry-import.schema.json, task DIP-6).
import { readFile, writeFile, mkdir } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { PoliteClient } from "./http.js";
import { parseIdentify, parseListRecords } from "./oai.js";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");

export function buildRecord(journal, identify, listing, sources) {
  const prov = (field, src) => ({ field, source: "ojs_oai", url: src.url, fetched_at: src.fetchedAt, sha256: src.sha256 });
  const website = journal.oai_base.replace(/\/oai\/?$/, "/");
  return {
    file_no: journal.file_no,
    title_en: journal.title_en,
    issns: listing.issns,
    issn_roles: "unknown",
    languages: listing.languages,
    website,
    repository_name: identify.repositoryName,
    warnings: [
      ...listing.rejectedIssns.map((v) => `invalid ISSN dropped: ${v}`),
      ...(listing.issns.length === 0 ? ["no valid ISSN found"] : []),
    ],
    provenance: [
      prov("issns", sources.listing),
      prov("languages", sources.listing),
      prov("repository_name", sources.identify),
      { field: "website", source: "derived_from_oai_base", url: journal.oai_base },
    ],
    records_sampled: listing.recordsUsed,
  };
}

async function main() {
  const args = process.argv.slice(2);
  const only = args.includes("--only") ? Number(args[args.indexOf("--only") + 1]) : null;
  const out = args.includes("--out") ? args[args.indexOf("--out") + 1] : path.join(root, "out/enrichment.json");

  const { journals } = JSON.parse(await readFile(path.join(root, "journals.json"), "utf8"));
  const todo = journals.filter((j) => j.oai_base && (only === null || j.file_no === only));
  const skipped = journals.filter((j) => !j.oai_base && (only === null || j.file_no === only)).length;
  const client = new PoliteClient({ logPath: path.join(root, "logs/http_requests.jsonl") });

  const results = [];
  for (const journal of todo) {
    try {
      const identify = await client.getText(`${journal.oai_base}?verb=Identify`);
      const listing = await client.getText(`${journal.oai_base}?verb=ListRecords&metadataPrefix=oai_dc`);
      results.push(buildRecord(journal, parseIdentify(identify.body), parseListRecords(listing.body), { identify, listing }));
    } catch (err) {
      results.push({ file_no: journal.file_no, title_en: journal.title_en, error: String(err.message ?? err) });
    }
  }

  await mkdir(path.dirname(out), { recursive: true });
  await writeFile(out, JSON.stringify({ generated_at: new Date().toISOString(), journals: results }, null, 2) + "\n");
  console.log(`enriched ${results.filter((r) => !r.error).length}/${todo.length}; ${skipped} without verified OAI endpoint skipped; wrote ${out}`);
}

if (process.argv[1] === fileURLToPath(import.meta.url)) await main();
