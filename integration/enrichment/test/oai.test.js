import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { parseListRecords, parseIdentify } from "../src/oai.js";
import { buildRecord } from "../src/enrich.js";

const xml = await readFile(new URL("./fixtures/oai_listrecords_sample.xml", import.meta.url), "utf8");

test("ISSNs are extracted from dc:source and article-citation sources are ignored", () => {
  const r = parseListRecords(xml);
  assert.deepEqual(r.issns, ["2707-9031", "2707-904X"]);
  assert.deepEqual(r.rejectedIssns, []);
  assert.equal(r.recordsUsed, 2);
});

test("language codes map to kk/ru/en", () => {
  assert.deepEqual(parseListRecords(xml).languages, ["en"]);
});

test("invalid check digit is reported, not stored", () => {
  const bad = xml.replaceAll("<dc:source>2707-9031", "<dc:source>2707-9032");
  const r = parseListRecords(bad);
  assert.deepEqual(r.issns, ["2707-904X"]);
  assert.deepEqual(r.rejectedIssns, ["2707-9032"]);
});

test("Identify keeps only the repository name, never the admin e-mail", () => {
  const identify = `<OAI-PMH><Identify><repositoryName>Test</repositoryName><adminEmail>a@b.c</adminEmail></Identify></OAI-PMH>`;
  assert.deepEqual(parseIdentify(identify), { repositoryName: "Test" });
});

test("record carries provenance for every enriched field", () => {
  const src = { url: "https://example.org/oai?verb=X", fetchedAt: "2026-10-24T00:00:00Z", sha256: "abc" };
  const rec = buildRecord(
    { file_no: 85, title_en: "J", oai_base: "https://example.org/index.php/ojs/oai" },
    { repositoryName: "J" }, parseListRecords(xml), { identify: src, listing: src });
  assert.equal(rec.website, "https://example.org/index.php/ojs/");
  assert.equal(rec.issn_roles, "unknown");
  for (const f of ["issns", "languages", "repository_name", "website"]) assert.ok(rec.provenance.some((p) => p.field === f));
  assert.ok(!JSON.stringify(rec).includes("@"));
});
