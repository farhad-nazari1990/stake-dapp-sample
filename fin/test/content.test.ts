import assert from "node:assert/strict";
import { test } from "node:test";
import { demoSnapshot, formatSnapshotAmount } from "../src/content/demo-snapshot.ts";
import { footerNav, footerResourceNav, href, publicNav, publicPageNav } from "../src/content/navigation.ts";
import { resolvePublished } from "../src/content/publication.ts";
import { resolveEvidence, resolveFaq, resolveRoute, validateContent, validateDestination, visibleNavigation } from "../src/content/resolve.ts";
import { destinations, type Path } from "../src/content/routes.ts";

test("published content has unique slugs, valid cross-links and backed evidence", () => {
  assert.deepEqual(validateContent(), []);
});

test("the illustrative homepage snapshot keeps exact four-place DEMO values", () => {
  assert.equal(formatSnapshotAmount(demoSnapshot.available), "100.0000");
  assert.equal(formatSnapshotAmount(demoSnapshot.staked), "25.0000");
  assert.equal(formatSnapshotAmount(demoSnapshot.rewards), "1.2500");
  assert.equal(formatSnapshotAmount(BigInt(0)), "0.0000");
  assert.equal(formatSnapshotAmount(BigInt(1)), "0.0001");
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

test("public chrome exposes only the published FIN navigation and demo destinations", () => {
  assert.deepEqual(visibleNavigation(publicPageNav).map(href), ["/products", "/explore", "/about"]);
  assert.deepEqual(visibleNavigation(publicNav).map(href), ["/products", "/explore", "/about", "/app"]);
  assert.deepEqual(visibleNavigation(footerResourceNav).map(href), ["/docs", "/privacy"]);
  assert.deepEqual(visibleNavigation(footerNav).map(href), [
    "/products", "/explore", "/about", "/app", "/docs", "/privacy",
  ]);
  assert.equal(href(destinations.home), "/");
  assert.equal(href(destinations.demo), "/app");
});

test("links across the marketing pages preserve published fragment destinations", () => {
  const products = resolveRoute("/products");
  const explore = resolveRoute("/explore");
  assert.ok(products && explore);
  const deepLinks = [...products.sections, ...explore.sections].flatMap(({ links }) => links ?? []);
  assert.ok(deepLinks.some((link) => href(link) === "/#faq"));
  assert.ok(deepLinks.some((link) => href(link) === "/docs#data"));
  for (const link of deepLinks) assert.equal(validateDestination(link), undefined);
});
