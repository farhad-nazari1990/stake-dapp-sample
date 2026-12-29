import type { Publication } from "./publication.ts";

export type Path = "/" | "/products" | "/explore" | "/about" | "/docs" | "/privacy"
  | "/app" | "/app/portfolio" | "/app/earn" | "/app/explore" | "/app/settings";

export type Destination = {
  path: Path;
  label: string;
  query?: string;
  anchor?: string;
};

type Section = {
  id: string;
  heading: string;
  text: string;
  links?: readonly Destination[];
};

export type Route = Publication & {
  path: Path;
  title: string;
  intro: string;
  sections: readonly Section[];
  primary: Destination;
  evidence?: readonly string[];
};

export const modes = ["deposit", "withdraw"] as const;
export const ranges = ["1M", "3M", "6M", "1Y"] as const;

export const destinations = {
  home: { path: "/", label: "Return home" },
  demo: { path: "/app", label: "Open demo" },
  deposit: { path: "/app/earn", query: "mode=deposit", label: "Try a deposit" },
  withdraw: { path: "/app/earn", query: "mode=withdraw", label: "Withdraw" },
  activity: { path: "/app/portfolio", anchor: "activity", label: "View activity" },
  docs: { path: "/docs", label: "Read documentation" },
  settings: { path: "/app/settings", label: "Simulation settings" },
} as const satisfies Record<string, Destination>;

export const homeSections = {
  introduction: { id: "introduction", heading: "A position explained", text: "Available units, staked units and rewards represent different parts of a demo position.",
    links: [{ path: "/products", label: "How deposits work" }] },
  performance: { id: "performance", heading: "Compare illustrative scenarios", text: "An illustrative index is separate from your demo balance.",
    links: [{ path: "/explore", label: "Explore scenarios" }] },
  provenance: { id: "provenance", heading: "Where the data comes from", text: "The FIN scenario uses fictional units, not live market data.",
    links: [{ path: "/docs", anchor: "data", label: "Read the data definitions" }] },
  walkthrough: { id: "walkthrough", heading: "Deposit, review, receipt", text: "Review a proposed balance change before confirming. A receipt records the outcome." },
  showcase: { id: "showcase", heading: "Explore the workspace", text: "Start with a position, an action or its activity history.",
    links: [{ path: "/app/portfolio", label: "Portfolio" }, { path: "/app/earn", label: "Earn" }, destinations.activity] },
  trust: { id: "trust", heading: "What a simulation can show", text: "The demo describes how actions change fictional balances, not how investments perform." },
  faq: { id: "faq", heading: "Frequently asked questions", text: "What to know before opening the demo.",
    links: [{ path: "/docs", anchor: "limitations", label: "Read the demo limitations" }] },
} as const satisfies Record<string, Section>;

export const routes: readonly Route[] = [
  {
    slug: "home", published: true, path: "/", title: "See where your stake goes.",
    intro: "Follow a simulated deposit from your available balance to your activity history.",
    primary: destinations.demo, evidence: ["simulation-scope"],
    sections: Object.values(homeSections),
  },
  {
    slug: "products", published: true, path: "/products", title: "How deposits work",
    intro: "Trace a simulated deposit from entry to receipt.", primary: destinations.deposit,
    sections: [
      { id: "deposit", heading: "Deposit", text: "Choose an amount from the available balance in DEMO units." },
      { id: "review", heading: "Review", text: "Compare the current and resulting balances before confirming." },
      { id: "receipt", heading: "Receipt", text: "A confirmed attempt moves units from available to staked and records the result." },
      { id: "limits", heading: "Withdrawal limits", text: "A withdrawal cannot exceed the staked balance. Neither action transfers real assets.",
        links: [{ path: "/", anchor: "faq", label: "Read the demo FAQ" }] },
    ],
  },
  {
    slug: "explore", published: true, path: "/explore", title: "Compare scenarios",
    intro: "Understand how fictional history will be compared.",
    primary: { path: "/app/explore", label: "Inspect scenario" },
    sections: [
      { id: "comparison", heading: "Common basis", text: "Compare observations on the same UTC dates, starting at the first common valid observation." },
      { id: "assumptions", heading: "Source and assumptions", text: "This outline has no comparison series yet. The planned index is illustrative, not a return forecast.",
        links: [{ path: "/docs", anchor: "data", label: "Read the data definitions" }] },
    ],
  },
  {
    slug: "about", published: true, path: "/about", title: "About the project",
    intro: "A frontend prototype for understanding staking mechanics.",
    primary: destinations.docs, evidence: ["simulation-scope"],
    sections: [
      { id: "scope", heading: "What is simulated", text: "The interface describes fictional deposits, withdrawals and their outcomes." },
      { id: "evidence", heading: "Evidence policy", text: "Fictional examples are labeled; unsupported performance and third-party claims are omitted.",
        links: [{ path: "/docs", anchor: "limitations", label: "Read the limitations" }] },
    ],
  },
  {
    slug: "docs", published: true, path: "/docs", title: "Simulation mechanics",
    intro: "Definitions and rules for the demo as specified.", primary: destinations.demo,
    sections: [
      { id: "glossary", heading: "Glossary", text: "DEMO is the unit of the simulation. Available units can be deposited; staked units can be withdrawn." },
      { id: "data", heading: "Data definitions", text: "Balances and rewards are separate from the illustrative historical index." },
      { id: "rounding", heading: "Amount precision", text: "Amounts use four decimal places. Inputs with excess precision should be corrected rather than silently rounded." },
      { id: "examples", heading: "Example", text: "Fictional example: a 10.2500 DEMO deposit moves that amount from available to staked and leaves rewards unchanged." },
      { id: "failures", heading: "Failure states", text: "Rejected and failed attempts do not move units. To retry, first resolve any connection or balance issue." },
      { id: "reset", heading: "Reload and reset", text: "The planned simulation restarts its seed scenario on reload. Reset will allow you to restart without leaving the workspace." },
      { id: "limitations", heading: "Limitations", text: "The current pages are outlines. No real wallet, trading, signing or transfers are available." },
    ],
  },
  {
    slug: "privacy", published: true, path: "/privacy", title: "Browser state",
    intro: "What the current prototype stores and links to.", primary: destinations.home,
    evidence: ["browser-state"],
    sections: [
      { id: "state", heading: "Browser state and links", text: "The current route outlines do not store account data or link to external services. Mode and range are URL selections." },
      { id: "hosting", heading: "Hosting practices", text: "Hosting practices are not documented here and still need review." },
    ],
  },
  {
    slug: "overview", published: true, path: "/app", title: "Overview",
    intro: "Understand what a demo position contains.", primary: { ...destinations.deposit, label: "Simulate deposit" },
    sections: [
      { id: "holdings", heading: "Holdings", text: "Available, staked and rewards balances are not yet active.",
        links: [{ path: "/app/portfolio", label: "Inspect positions" }] },
      { id: "history", heading: "History and recent activity", text: "No activity records or chart are available in this outline.",
        links: [destinations.activity] },
    ],
  },
  {
    slug: "portfolio", published: true, path: "/app/portfolio", title: "Portfolio",
    intro: "Inspect positions and the history of simulated actions.", primary: destinations.withdraw,
    sections: [
      { id: "positions", heading: "Positions", text: "Position balances and charts are not yet available.", links: [destinations.deposit] },
      { id: "activity", heading: "Activity", text: "No receipts are available in this outline." },
    ],
  },
  {
    slug: "earn", published: true, path: "/app/earn", title: "Earn",
    intro: "Choose how units will move between available and staked balances.", primary: destinations.docs,
    sections: [
      { id: "summary", heading: "Decision summary", text: "The planned quote shows the DEMO amount, simulated fee and resulting balances." },
      { id: "review", heading: "Review and confirmation", text: "Amount entry and confirmation are not implemented yet. No submission can move units." },
    ],
  },
  {
    slug: "analysis", published: true, path: "/app/explore", title: "Scenario analysis",
    intro: "Select a comparison window for the illustrative index.", primary: { path: "/app/earn", label: "Try scenario" },
    sections: [
      { id: "comparison", heading: "Period comparison", text: "The chart and corresponding data table are not yet available." },
      { id: "method", heading: "Method and source", text: "The planned series uses synthetic daily observations with gaps preserved.",
        links: [{ path: "/docs", anchor: "data", label: "Data definitions" }] },
    ],
  },
  {
    slug: "settings", published: true, path: "/app/settings", title: "Simulation settings",
    intro: "Review the states that future simulation controls will reproduce.",
    primary: { path: "/app", label: "Return to overview" },
    sections: [
      { id: "scenario", heading: "Outcome and availability", text: "Outcome, demo connection and data availability controls are not yet enabled." },
      { id: "reset", heading: "Reset", text: "When the demo supports balance changes, reset will restore the original scenario after confirmation.",
        links: [{ path: "/docs", anchor: "reset", label: "Read about reset" }] },
    ],
  },
];
