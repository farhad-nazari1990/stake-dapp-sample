import { destinations, modes, ranges, type Destination } from "./routes.ts";

export const publicPageNav = [
  { path: "/products", label: "Products" },
  { path: "/explore", label: "Explore" },
  { path: "/about", label: "About" },
] as const satisfies readonly Destination[];

export const publicNav = [...publicPageNav, destinations.demo] as const;

export const footerResourceNav = [
  { path: "/docs", label: "Documentation" },
  { path: "/privacy", label: "Privacy" },
] as const satisfies readonly Destination[];

export const footerNav = [...publicNav, ...footerResourceNav] as const;

export const workspaceNav = [
  { path: "/app", label: "Overview" },
  { path: "/app/portfolio", label: "Portfolio" },
  { path: "/app/earn", label: "Earn" },
  { path: "/app/explore", label: "Explore" },
  { path: "/app/settings", label: "Settings" },
] as const satisfies readonly Destination[];

export const modeNav = modes.map((mode): Destination => ({
  path: "/app/earn", query: `mode=${mode}`, label: mode === "deposit" ? "Deposit" : "Withdraw",
}));

export const rangeNav = ranges.map((range): Destination => ({
  path: "/app/explore", query: `range=${range}`, label: range,
}));

export function href({ path, query, anchor }: Destination): string {
  return `${path}${query ? `?${query}` : ""}${anchor ? `#${anchor}` : ""}`;
}
