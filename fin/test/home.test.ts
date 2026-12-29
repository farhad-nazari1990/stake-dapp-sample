import assert from "node:assert/strict";
import { test } from "node:test";
import { faq } from "../src/content/faq.ts";
import { href } from "../src/content/navigation.ts";
import { resolveEvidence, resolveFaq, resolveRoute, validateDestination } from "../src/content/resolve.ts";
import { homeSections } from "../src/content/routes.ts";

test("homepage registry preserves section order and approved destinations", () => {
  const home = resolveRoute("/");
  assert.ok(home);
  assert.deepEqual(home.sections.map(({ id }) => id), [
    "introduction", "performance", "provenance", "walkthrough", "showcase", "trust", "faq",
  ]);
  assert.equal(href(home.primary), "/app");
  assert.equal(href(homeSections.performance.links[0]), "/explore");
  assert.deepEqual(homeSections.showcase.links.map(href), ["/app/portfolio", "/app/earn", "/app/portfolio#activity"]);
  for (const section of home.sections) {
    for (const link of section.links ?? []) assert.equal(validateDestination(link), undefined);
  }
});

test("homepage FAQ resolves only published questions with approved evidence", () => {
  for (const slug of ["demo", "fees", "reset", "limitations"]) {
    const entry = resolveFaq(slug);
    assert.ok(entry?.published && resolveEvidence(entry.evidence));
  }
  assert.equal(resolveFaq("unpublished"), undefined);
  assert.equal(faq.filter(({ slug }) => resolveFaq(slug)).length, 4);
});
