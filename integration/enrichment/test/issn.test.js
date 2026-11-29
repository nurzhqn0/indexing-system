import test from "node:test";
import assert from "node:assert/strict";
import { normalizeIssn, validIssn, checkDigit } from "../src/issn.js";

test("hyphen, space and case variants normalise to one form", () => {
  for (const v of ["2707-9031", "27079031", "2707 9031"]) assert.equal(normalizeIssn(v), "2707-9031");
  assert.equal(normalizeIssn("0378-595x"), "0378-595X");
});

test("check digit is verified", () => {
  assert.equal(validIssn("2707-9031"), "2707-9031");
  assert.equal(validIssn("2707-904X"), "2707-904X");
  assert.equal(validIssn("2707-9032"), null);
  assert.equal(checkDigit("2707903"), "1");
});

test("malformed values are rejected", () => {
  for (const v of ["", null, "123", "ABCD-EFGH", "2707-90311"]) assert.equal(validIssn(v), null);
});
