import type { Publication } from "./publication.ts";

type Evidence = Publication & {
  label: string;
  provenance: string;
  date: string | null;
  scope: string;
  approval: "brief" | "verified" | "pending";
};

export const evidence: readonly Evidence[] = [
  {
    slug: "simulation-scope",
    published: true,
    label: "Simulation specification",
    provenance: "Forest Ledger FIN project brief",
    date: null,
    scope: "Fictional DEMO units; no real funds, wallet, signing or chain calls.",
    approval: "brief",
  },
  {
    slug: "browser-state",
    published: true,
    label: "Current site implementation",
    provenance: "Task 02 app routes and layouts",
    date: null,
    scope: "The route outlines do not store a simulation account or link to external services.",
    approval: "verified",
  },
];
