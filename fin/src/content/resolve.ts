import { evidence } from "./evidence.ts";
import { faq } from "./faq.ts";
import { footerNav, href, modeNav, publicNav, rangeNav, workspaceNav } from "./navigation.ts";
import { resolvePublished } from "./publication.ts";
import { modes, ranges, routes, type Destination, type Path } from "./routes.ts";

export function resolveRoute(path: Path) {
  const record = routes.find((route) => route.path === path);
  return record && resolvePublished(routes, record.slug);
}

export function resolveEvidence(slug: string) {
  const record = resolvePublished(evidence, slug);
  return record?.approval === "pending" ? undefined : record;
}

export function resolveFaq(slug: string) {
  const record = resolvePublished(faq, slug);
  return record && resolveEvidence(record.evidence) ? record : undefined;
}

export function visibleNavigation(links: readonly Destination[]) {
  return links.filter(({ path }) => resolveRoute(path));
}

export function validateDestination(link: Destination): string | undefined {
  const route = resolveRoute(link.path);
  if (!route) return `Unavailable route: ${href(link)}`;
  if (link.anchor && link.anchor !== "main" &&
      !route.sections.some(({ id }) => id === link.anchor)) {
    return `Missing anchor: ${href(link)}`;
  }

  if (!link.query) return;
  const parameters = Array.from(new URLSearchParams(link.query));
  const valid = parameters.length === 1 && parameters.every(([key, value]) =>
    (link.path === "/app/earn" && key === "mode" && modes.some((mode) => mode === value)) ||
    (link.path === "/app/explore" && key === "range" && ranges.some((range) => range === value)),
  );
  if (!valid) return `Invalid query: ${href(link)}`;
}

export function validateContent(): string[] {
  const issues: string[] = [];

  function checkUnique(values: readonly string[], label: string) {
    const seen = new Set<string>();
    for (const value of values) {
      if (seen.has(value)) issues.push(`Duplicate ${label}: ${value}`);
      seen.add(value);
    }
  }

  checkUnique(routes.map(({ slug }) => slug), "route slug");
  checkUnique(routes.map(({ path }) => path), "route path");
  checkUnique(faq.map(({ slug }) => slug), "FAQ slug");
  checkUnique(evidence.map(({ slug }) => slug), "evidence slug");

  const links = [...publicNav, ...footerNav, ...workspaceNav, ...modeNav, ...rangeNav];
  for (const route of routes.filter(({ published }) => published)) {
    checkUnique(["main", ...route.sections.map(({ id }) => id)], `anchor on ${route.path}`);
    links.push(route.primary, ...route.sections.flatMap(({ links }) => links ?? []));
    for (const slug of route.evidence ?? []) {
      if (!resolveEvidence(slug)) issues.push(`Missing evidence ${slug} on ${route.path}`);
    }
  }
  for (const record of faq.filter(({ published }) => published)) {
    if (!resolveFaq(record.slug)) issues.push(`Missing evidence for FAQ ${record.slug}`);
  }
  for (const link of links) {
    const issue = validateDestination(link);
    if (issue) issues.push(issue);
  }
  return issues;
}
