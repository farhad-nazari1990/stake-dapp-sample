# Forest Ledger · FIN wireframes

Task 01 design only. See [route acceptance map](frontend-status.md). English, LTR.
Read each row left to right, then down; preserve that DOM order when stacking.
Monochrome key: **█** charcoal band, **░** light gray evidence, unmarked white,
**[action]** black primary. Numbers are grid spans; + means adjacent, / starts
a row. Unnumbered blocks fill the row. × repeats equal rows. Each page starts
with its sole H1; named sections are H2, repeated item titles H3, controls
and metrics use labels. One main. Each action below names the page goal;
repeated links to it are not competing goals.

## Shared frames

| Frame | 1440 · 12 columns | 768 · 8 columns | 390 · 4 columns |
|---|---|---|---|
| Public header | Brand 3 + links 6 + demo 3 | Brand 3 + demo 3 + menu 2 | Brand 2 + demo 1 + menu 1 |
| Public footer | Brand 4 + pages 4 + policies 4 | Brand 4 + pages 2 + policies 2 | Brand / pages / policies |
| Workspace | Fixed 264 rail beside top bar / content within remaining width | Menu + status + exit above stacked content | Menu + exit / status / stacked content |

Public max 1200; tablet sides/gaps 24/24, phone 20/16. Prose max 720.
Sticky header 80 desktop, 64 compact; █ over home hero, white after it and
on inner pages. Workspace top bar 68 (grow to fit), main inset 24–32,
16 on phone. Below 1024 replace rail with drawer. Always show
“Simulation · No real funds” and explain reload before actions.

## Home · /

| Section in order | 1440 | 768 | 390 |
|---|---|---|---|
| █ H1 See where your *stake* goes. | Copy 7 + visual 5 | Copy 5 + visual 3 | Decorative visual / copy / full CTA |
| ░ Example DEMO snapshot | Available 4 + staked 4 + rewards 4 | Available 3 + staked 3 + rewards 2 | Available / staked / rewards |
| Introduction | Balance & units 4 + position 4 + activity & status 4 | Balance & units 2 + position 4 + activity & status 2 | Balance & units / position / activity & status |
| █ Performance | Method 5 + illustrative index 7 | Method / index | Method / index |
| ░ Scenario provenance | Source 6 + limits 6 | Source 4 + limits 4 | Source / limits |
| Walkthrough | Deposit 4 + review 4 + receipt 4 | Deposit / review / receipt | Deposit / review / receipt |
| █ Showcase | Tabs 4 + preview and link 8 | Tabs / preview and link | Tabs / preview and link |
| Trust | (6 + 6) ×2 | (4 + 4) ×2 | Boundary / origin / review / history |
| ░ FAQ | Title 4 + accordion 8 | Title / accordion | Title / accordion |
| █ Closing | Invitation 8 + [Open demo] 4 | Invitation 5 + CTA 3 | Invitation / CTA |

Hero: “Follow a simulated deposit from your available balance to your activity history.”
[Open demo] and secondary Products. Position preview capped at 360px, matching
the strip snapshot. FAQ covers demo, fees, reset and limitations. If chart
data is unavailable, retain method and comparison link; FAQ remains reachable.

## Public inner pages

| Route · H1 | 1440 | 768 | 390 |
|---|---|---|---|
| /products · How deposits work | Intro / deposit 4 + review 4 + receipt 4 / ░ before 6 + after 6 / withdrawal limits / limitations / FAQ / [Try a deposit] | Intro / steps stacked / ░ before 4 + after 4 / limits / limitations / FAQ / CTA | Intro / deposit / review / receipt / ░ before / after / limits / limitations / FAQ / CTA |
| /explore · Compare scenarios | Basis 4 + ░ comparison 8 / source / assumptions / limits / [Inspect scenario] | Basis / ░ comparison / source / assumptions / limits / CTA | Basis / ░ table / source / assumptions / limits / CTA |
| /about · About Forest Ledger | Scope 6 + ░ simulated boundary 6 / evidence policy / [Read documentation] | Scope 4 + ░ boundary 4 / policy / CTA | Scope / ░ boundary / policy / CTA |
| /docs · Simulation mechanics | Contents 4 + ░ article 8 / [Open demo] | Contents / ░ article / CTA | Contents / ░ article / CTA |
| /privacy · Browser state | ░ State 7 + external links 5 / hosting unknowns / [Return home] | ░ State / links / unknowns / CTA | ░ State / links / unknowns / CTA |

Products uses one reducer example, not separate estimates; recover via FAQ.
Comparison uses common UTC dates and basis; show gaps, never substitute zero,
and offer method via documentation. About links to scope definitions; docs
includes worked examples and retry instructions, with contents for reorientation.
Privacy reports observed behavior only; return home even if hosting is unknown.

## Workspace

| Route · H1 | 1440 | 768 | 390 |
|---|---|---|---|
| /app · Overview | Account / ░ metrics 4+4+4 / history 7 + recent activity 5 / [Simulate deposit] | Account / ░ metrics 3+3+2 / history / recent / CTA | Account / ░ available / staked / rewards / history / recent / CTA |
| /app/portfolio · Portfolio | Positions 5 + ░ chart and table 7 / activity filter / results 8 + receipt 4 / [Withdraw] | Positions / ░ chart and table / filter / results / receipt / CTA | Positions / ░ chart and table / filter / results / receipt / CTA |
| /app/earn · Earn | ░ summary 57% + form 43% / [Review] in form | ░ summary / form / review | ░ summary / form / review |
| /app/explore · Scenario analysis | Series 4 + range 8 / ░ chart 8 + period comparison 4 / table / method and source / [Try scenario] | Series / range / ░ chart / comparison / table / method and source / CTA | Series / range / ░ chart / comparison / table / method and source / CTA |
| /app/settings · Simulation settings | Outcome 6 + connection and network 6 / availability / ░ effects / [Apply scenario] / reset | Outcome / connection / network / availability / ░ effects / apply / reset | Outcome / connection / network / availability / ░ effects / apply / reset |

Earn: 24 gap, form max 440, padding/radius 24. Show mode, available or
withdrawable balance, labeled DEMO amount, Max, zero simulated fee, resulting
balances and simulation notice. Review replaces the primary with [Confirm
simulation]; Cancel returns to edit. Receipt shows status and activity link.
All widths: named chart with equivalent table, contain wide data locally.
History is illustrative, never derived from live balances.

## Navigation and recovery trace

- Skip → current path and query with #main. Public brand → /; header and
  drawer → /products, /explore, /about, /app. Footer repeats public pages
  plus /docs and /privacy. Home hero and closing → /app; performance → /explore.
  Showcase tabs change local previews; Portfolio → /app/portfolio,
  Earn → /app/earn, Activity → /app/portfolio#activity.
- Products → /app/earn?mode=deposit or /#faq. Public Explore → /app/explore
  or /docs#data. About → /docs or /docs#limitations. Docs → /app.
  Article contents in order: /docs#glossary, /docs#data, /docs#rounding,
  /docs#examples, /docs#failures, /docs#reset, /docs#limitations.
  Privacy → /. Offset anchored headings below sticky chrome.
- Rail/drawer → /app, /app/portfolio, /app/earn, /app/explore, /app/settings;
  exit → /. Overview → Portfolio for positions, /app/portfolio#activity
  for history details, /app/earn?mode=deposit for first or additional deposit.
  Portfolio → /app/earn?mode=withdraw; no position → deposit instead.
  Clear empty status filter locally; select an activity row for its receipt.
- Earn mode links → /app/earn?mode=deposit or /app/earn?mode=withdraw.
  Bare or unknown mode defaults to deposit. Confirmed → /app/portfolio#activity.
  Invalid amount → inline correction; stale review → refreshed edit with reason;
  rejected/failed → retry retained amount with new ID. Pending locks repeat
  confirmation and settings edits, not navigation.
- Analysis → /app/earn. Range links → /app/explore?range=1M,
  /app/explore?range=3M, /app/explore?range=6M, /app/explore?range=1Y.
  Proposed fallback 1M. Refresh retains range; Back/Forward restore URL
  selections. Series toggles are local. No valid points → change window.
- Settings apply in place; reset → cancel or confirm seed restoration.
  Loading → ready, empty, unavailable or error. Empty → start or change
  scenario; unavailable/error → retry or /app/settings. Disconnected →
  Connect demo → Switch simulated network if needed → ready. Keep recovery
  outside failing panels. Unknown URL → /; route error → retry or home.
  Drawer/dialog: keyboard access, Escape, focus return. Announce status changes.
