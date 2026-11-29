// Parse OAI-PMH oai_dc responses of an OJS journal into journal-level facts.
import { XMLParser } from "fast-xml-parser";
import { validIssn } from "./issn.js";

const LANG = { eng: "en", rus: "ru", kaz: "kk", en: "en", ru: "ru", kk: "kk" };

const parser = new XMLParser({
  ignoreAttributes: false,
  attributeNamePrefix: "@_",
  removeNSPrefix: true,
  parseTagValue: false,
});

const asArray = (v) => (v === undefined ? [] : Array.isArray(v) ? v : [v]);
const text = (v) => (typeof v === "object" && v !== null ? v["#text"] ?? "" : String(v ?? ""));

export function parseListRecords(xml) {
  const doc = parser.parse(xml);
  const records = asArray(doc?.["OAI-PMH"]?.ListRecords?.record);
  const issns = new Map();
  const rejected = new Set();
  const languages = new Set();
  const publishers = new Set();
  let used = 0;

  for (const rec of records) {
    if (rec?.header?.["@_status"] === "deleted") continue;
    const dc = rec?.metadata?.dc;
    if (!dc) continue;
    used++;
    for (const raw of asArray(dc.source)) {
      const value = text(raw).trim();
      if (!/^\d{4}[-\s]?\d{3}[\dXx]$/.test(value)) continue;
      const ok = validIssn(value);
      if (ok) issns.set(ok, (issns.get(ok) ?? 0) + 1);
      else rejected.add(value);
    }
    for (const raw of asArray(dc.language)) {
      const code = LANG[text(raw).trim().toLowerCase()];
      if (code) languages.add(code);
    }
    for (const raw of asArray(dc.publisher)) {
      const name = text(raw).trim();
      if (name) publishers.add(name);
    }
  }

  return {
    recordsUsed: used,
    issns: [...issns.keys()].sort(),
    rejectedIssns: [...rejected].sort(),
    languages: [...languages].sort(),
    publishers: [...publishers].sort(),
  };
}

// Only the repository name is kept from Identify; the admin e-mail is personal data (NFR-09).
export function parseIdentify(xml) {
  const id = parser.parse(xml)?.["OAI-PMH"]?.Identify;
  return { repositoryName: text(id?.repositoryName).trim() || null };
}
