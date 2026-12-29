import assert from "node:assert/strict";
import { test } from "node:test";
import { resolvePublished } from "../src/content/publication.ts";
import { resolveEvidence, resolveFaq, resolveRoute, validateContent, validateDestination } from "../src/content/resolve.ts";
import type { Path } from "../src/content/routes.ts";

test("published content has unique slugs, valid cross-links and backed evidence", () => {
  assert.deepEqual(validateContent(), []);
});

test("every approved FIN route resolves", () => {
  const paths: readonly Path[] = [
    "/", "/products", "/explore", "/about", "/docs", "/privacy",
    "/app", "/app/portfolio", "/app/earn", "/app/explore", "/app/settings",
  ];
  for (const path of paths) assert.equal(resolveRoute(path)?.path, path);
});

test("resolver returns published records but excludes drafts and absent records", () => {
  const records = [{ slug: "visible", published: true }, { slug: "draft", published: false }];
  assert.equal(resolvePublished(records, "visible"), records[0]);
  assert.equal(resolvePublished(records, "draft"), undefined);
  assert.equal(resolvePublished(records, "missing"), undefined);
  assert.equal(resolveFaq("missing"), undefined);
  assert.equal(resolveEvidence("missing"), undefined);
});

test("invalid anchors and queries are rejected", () => {
  assert.match(validateDestination({ path: "/docs", label: "Missing", anchor: "missing" }) ?? "", /Missing anchor/);
  assert.match(validateDestination({ path: "/app/earn", label: "Invalid", query: "mode=send" }) ?? "", /Invalid query/);
  assert.match(validateDestination({ path: "/app/explore", label: "Duplicate", query: "range=1M&range=3M" }) ?? "", /Invalid query/);
  assert.equal(validateDestination({ path: "/app/portfolio", label: "Activity", anchor: "activity" }), undefined);
});
