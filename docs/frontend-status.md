# Frontend Project Status

FIN Backend Task 13 packages the existing backend without frontend changes.
The [performance follow-up](fin-backend/status.md) preserves the HTTP contract.
See the [local operations guide](fin-backend/operations.md).

Publication preparation: removed the two generated Next.js audit and
quarantine trees from the Git index without deleting local files. Added
ignore rules and LF normalization. Frontend behavior is unchanged.
The existing history still contains a 132,537,868-byte Turbopack cache
blob; index cleanup does not remove the GitHub publication blocker.

FIN Backend Task 12 rechecked the existing HTTP contract on local Anvil,
including per-wallet staking payouts and outstanding referral balances.
No frontend implementation changes. See [verification](fin-backend/status.md).

FIN Backend Task 11 added analytics endpoints without changing frontend
code. See the [backend analytics verification](fin-backend/status.md).

FIN Backend Task 10 shipped the read-only API contract without changing
frontend code. See the [API runbook](fin-backend/api.md).

FIN Backend Task 09 changed no frontend code. See the
[projection and recovery verification](fin-backend/status.md).

FIN Backend Task 08 changed no frontend code. See the
[canonical ingestion verification](fin-backend/status.md).

FIN Backend Task 07 changed no frontend code or behavior. See the
[persistence and gateway verification](fin-backend/status.md).

FIN Backend Task 06 changed no frontend code or behavior. Deployment evidence is
recorded in the [FIN backend status](fin-backend/status.md).

## Task 08 · FIN homepage composition

- [Homepage](../fin/src/app/(marketing)/page.tsx) now renders the introduction,
  illustrative comparison, provenance, deposit/review/receipt walkthrough,
  Portfolio/Earn/Activity showcase, transparency grid and FAQ in FIN order.
  It retains the hero, snapshot strip, existing section anchors and one
  closing demo section; header and footer are unchanged.
- [Home sections](../fin/src/components/marketing/home-sections.tsx) reuse
  Section, Card, Tabs, Accordion and the static SeriesChart with its equivalent
  table. The chart uses the shared synthetic fixtures and normalization for
  the UTC month ending 2024-12-31; method and Explore link remain visible
  if the comparison fails. Copy and links use the [route registry](../fin/src/content/routes.ts);
  approved evidence governs the product boundary and FAQ content.
- The centered 360px position preview and showcase are read-only HTML, not
  screenshots. The available, staked and rewards values come from the
  shared seed. Earn is unsubmitted and Activity has no receipt; both are
  placeholders to replace with real workspace UI when those features ship.
  The walkthrough uses original, decorative 96×72 inline SVGs with no
  third-party asset or separate request.
- [Homepage styles](../fin/src/styles/home.css) use the existing responsive
  grid, ivory/limestone/forest surfaces, an asymmetric desktop chart, and
  stacked compact-width layouts. Tabs reuse the existing keyboard and
  hidden-panel behavior; no-JS visitors retain navigation links. FAQ and
  chart table use native disclosures. No new dependencies.

### Verification

- **PASS** ESLint excluding generated caches, TypeScript, and
  `npm.cmd test` (16/16: 14 existing and 2 [homepage tests](../fin/test/home.test.ts)).
- **PASS** standalone React render: sections in order, one H1/main/footer
  and closing action, approved links, tab and FAQ markup, 32 daily rows
  rebased to 100.00, and chart/evidence fallbacks.
- **UNTESTED** production build, browser layout, contrast, keyboard and
  assistive-technology behavior, and performance. No Next server/build
  commands or cache changes. No known source blocker.

Manual: open / at 320, 390, 480, 640, 768, 1024, 1280, 1440 and 1536px.
Check full-page rhythm in color and grayscale, no horizontal overflow,
uncropped copy, chart/table readability and stable preview layout. Tab
through navigation and use Left/Right/Home/End in the showcase; confirm
inactive panels are skipped. Open FAQ and the chart table with the keyboard.
Check approved destinations and browser Back, the #faq anchor offset, and
header/drawer transitions. Reload without JavaScript to verify static
content, table, FAQ and showcase fallback links.

## Task 07 · FIN exact values and comparison charts

- [Formatting](../fin/src/lib/format.ts) uses en-US grouping, bigint DEMO
  ten-thousandths, USD cents, percentage basis points and index hundredths.
  Reject malformed or over-precision decimal strings rather than truncate.
  Signed changes use +/−, zero stays unsigned, null displays —. Compact
  totals expose a short label and a full accessible alternative. Display
  ratios round nearest, ties away from zero. BigInt constructors retain the
  ES2017 target. The [account snapshot](../fin/src/content/demo-snapshot.ts)
  remains the sole seed; the evidence strip uses the shared formatter.
- [Synthetic history](../fin/src/content/illustrative-history.ts) has two
  deterministic integer cycles across all 366 UTC dates of 2024, independent
  of account state. [Series utilities](../fin/src/features/portfolio/series.ts)
  align by UTC day in inclusive 1/3/6-month or one-year windows, clamping
  month ends. Input order is irrelevant; duplicate/invalid dates, negative
  or non-bigint observations throw. Both indexes start at 100 on the first
  shared positive day. Subsequent zero is valid. Missing days remain gaps.
  Changes use the last common day and require two comparable dates.
- [Charts](../fin/src/components/charts): plot.ts derives bounded coordinates,
  path breaks and table labels together. series-chart.tsx and chart.css render
  responsive SVG, solid/circle and dashed/square series, source, dates,
  summary and native disclosure table. inspection.tsx loads inspector.tsx
  on demand for a keyboard/touch slider, guide and full daily readout.
  No new dependency. Only the [development specimen](../fin/src/app/dev/specimen/specimen.tsx)
  demonstrates the charts and loading, stale, empty, unavailable and error states.

### Verification

- **PASS** ESLint with generated caches excluded, strict typecheck, and
  `npm.cmd test` (14/14: 7 previous + 7 [finance tests](../fin/test/finance.test.ts)).
  [Test discovery](../fin/package.json) now includes all test/*.test.ts files.
  Node emitted non-failing module-type warnings. Coordinate tests cover three
  widths, not actual browser resizing.
- **PASS** standalone React render: both themes, two 32-row tables, December 15
  gap, inspection trigger, state messages and unchanged homepage seed values.
- **UNTESTED** build, browser rendering, assistive technology, contrast and
  performance. No Next.js server/build or cache changes. No known source blocker.

Manual: open /dev/specimen in development. Resize through 320, 768 and 1440px;
check axis legibility, plot height, non-color markers and local table scrolling.
Activate Inspect dates, Tab to the slider, use arrows/Home/End and touch drag.
Compare the guide and announced values with Daily index values, especially
2024-12-15 (B missing, not zero). Check the dark stale example and fallback
states. Disable JS and confirm the summary, graph and table remain usable.

## Task 06 · FIN homepage hero and evidence strip

The [home page](../fin/src/app/(marketing)/page.tsx) now renders a server
[Hero](../fin/src/components/marketing/hero.tsx) and
[EvidenceStrip](../fin/src/components/marketing/evidence-strip.tsx) before
the existing outlines. [RouteOutline](../fin/src/components/layout/route-outline.tsx)
omits its old intro only on home, retaining FAQ and other fragment targets.
The [sentinel](../fin/src/components/layout/marketing.ts) now identifies the
whole hero. The existing header observes its lower edge: dark above the
boundary, solid light beyond, light mobile drawer. Header and footer unchanged.

- [Home CSS](../fin/src/styles/home.css), [global import](../fin/src/app/globals.css)
  and [marketing width rule](../fin/src/styles/marketing.css): full forest
  backdrop, existing container and grid, 7/5 desktop (760–840px minimum
  varying by width), 5/3 tablet (680px minimum), natural growth for copy.
  Phones stack the high-set illustration, disclosure, copy and full-width
  primary action. Short screens reduce the art footprint, not the heading.
  The live Manrope H1 uses Instrument Serif italic only for “stake”.
  Open demo and Products link to /app and /products without client state.
- The light panel immediately follows the hero. A labeled definition list
  displays Available 100.0000, Staked 25.0000 and Rewards 1.2500, each in
  DEMO, identified as illustrative simulation data. The [snapshot](../fin/src/content/demo-snapshot.ts)
  holds exact four-place integers, not balances from a session. Tabular figures
  stack on phones, span 3/3/2 at tablet and 4/4/4 on desktop.

### Asset and performance

Only starter SVG icons were available. [balance-trays.svg](../fin/public/images/hero/balance-trays.svg)
is original hand-authored local vector geometry, 1600 × 900, 3,235 bytes,
with two offset matte trays, soft shadow shapes and one copper channel.
No third-party artwork or license dependency; an implementation fallback,
not approved brand artwork, product evidence or a screenshot. Desktop focus
is near 75%/50%, with the left 55% quiet and a four-stop forest overlay.
Mobile reuses the right half in a 4:5 frame with a lower forest fade.
Decorative empty alt and aria-hidden keep copy and evidence in HTML.
Intrinsic dimensions and a reserved frame prevent the asset from sizing the
copy. Eager local SVG, no raster optimizer, speculative preload, new runtime
dependencies, animation or client components. Missing art leaves the solid
forest background and all content/actions intact.

### Verification

- **PASS** ESLint from fin (`npm.cmd run lint -- --ignore-pattern '.next.*/**'`,
  regular .next excluded by config), `npm.cmd run typecheck`, and
  `npm.cmd test` (7/7, including [snapshot precision](../fin/test/content.test.ts);
  existing non-failing Node module-type warning).
- **PASS** standalone React static render with homepage pathname stub:
  one H1, exact copy, emphasis, disclosure, destinations, decorative image
  dimensions, single sentinel, immediately following ordered metrics and FAQ.
  SVG XML parsing and internal reference checks passed.
- **UNTESTED** production build, hydrated behavior, viewport screenshots,
  visual balance, actual contrast, assistive technology and Web Vitals.
  No Next build/dev/start or cache changes. No implementation blocker.

### Developer browser checks

From fin outside the sandbox, run `npm.cmd run build`, then `npm.cmd run start`.
Open / at 100% zoom. Hard reload and capture a screenshot at each CSS viewport:

| Viewport | Check |
|---|---|
| 320 × 568 | Short brand and compact art; check headline wraps, primary visibility, full-width CTA and stacked values without clipping. |
| 390 × 844 | Check high tray composition, forest fade before copy, both actions and stacked metrics. |
| 768 × 1024 | Check 5/3 split, compact header, clear text/art separation and 3/3/2 figures with units beneath. |
| 1024 × 768 | Check desktop navigation, 7/5 split, 760px hero minimum and equal metric columns. |
| 1440 × 900 | Check centered 1200px container, headline rhythm, right-hand focus and complete evidence panel after scrolling. |

At each width, confirm no horizontal page scroll, visible focus and readable
contrast. Tab from Skip to content through both actions; activate each and
use Back. Scroll past the hero and back to confirm stable light/dark switching.
Open Menu on compact widths, check the light drawer and Escape focus return.
Check /#faq below the header. Reload with JS disabled and with the SVG
blocked to check copy, actions and fallback. Check reduced motion, asset
requests, hydration console and layout shifts; measure LCP before reporting it.

## Task 05 · FIN public navigation and layout

- [Marketing layout](../fin/src/app/(marketing)/layout.tsx) remains a Server
  Component: native skip link, a focusable main, sticky header and compact
  [footer](../fin/src/components/layout/site-footer.tsx). The footer uses the
  approved page and resource groups, demo CTA and simulation disclosure. No
  external links or invented contacts. The [home route](../fin/src/app/(marketing)/page.tsx)
  adds the Task 05 closing demo action only; there is no hero or new marketing section.
- The [header client island](../fin/src/components/layout/site-header.tsx) uses
  the current pathname for `aria-current` and initial theme. An IntersectionObserver
  tracks when the existing homepage intro passes the header. A ResizeObserver
  keeps the threshold aligned with header height. No scroll listener or
  theme-dependent geometry. Task 06 can move the
  [sentinel ID](../fin/src/components/layout/marketing.ts) from the
  [outline intro](../fin/src/components/layout/route-outline.tsx) to the actual hero.
- [Marketing styles](../fin/src/styles/marketing.css) are imported by
  [globals.css](../fin/src/app/globals.css) and replace the outline-only rules
  in [layout.css](../fin/src/styles/layout.css). The header is 64px below 1024px
  and 80px at desktop, with a short visible brand at 320px and the full
  accessible name. The footer stacks on phones, uses 4/2/2 columns at tablet
  and 4/4/4 at desktop. Public scroll padding retains clearance above anchors.
- The [mobile drawer](../fin/src/components/ui/dialog.tsx) reuses the native
  Task 04 modal, adding optional trigger styling, light surface, close ref and
  fallback focus. Escape/Close restores focus to Menu; a desktop resize closes
  it and focuses the visible brand. Link selection and pathname changes dismiss
  it, releasing the scroll lock. Nav rendering is shared in
  [SiteLinks](../fin/src/components/layout/site-links.tsx) and destinations and
  branding stay in [navigation.ts](../fin/src/content/navigation.ts) and
  [site.ts](../fin/src/content/site.ts).
- [Public error recovery](../fin/src/app/(marketing)/error.tsx) offers retry or
  home; the [not-found page](../fin/src/app/not-found.tsx) retains its home
  destination. No dependencies, URL changes or workspace shell changes.

### Task 05 verification

- **PASS** `npm.cmd run lint -- --ignore-pattern '.next.*/**'` (regular
  `.next` excluded by existing ESLint config); `npm.cmd run typecheck`.
- **PASS** `npm.cmd test`: six tests, including two focused
  [navigation contract tests](../fin/test/content.test.ts); existing non-failing Node
  module-type warning. Standalone React static markup smoke passed for the home
  and products header states, current link, skip target, header/main/footer,
  CTA/resource destinations and error/not-found recovery. It did not run Next
  or hydrate the client island.
- **UNTESTED** production build/HTTP and browser interaction, layout, contrast
  and assistive technologies. No Next build/dev/start or cache changes were
  performed. No source implementation blocker remains.

### Manual browser verification (developer environment)

1. Open `/` at 320, 768 and 1440px. Check no horizontal overflow; Menu is
   present below 1024px only, desktop links appear at 1024px, footer columns
   reflow and the header measures 64/80px. Scroll down past the existing
   intro and back: dark changes to opaque light and back without a jump.
2. At 320px, open Menu from the dark header using touch and keyboard. Confirm
   the drawer is light and named Main menu. Tab/Shift+Tab should remain in the
   modal, with visible focus. Press Escape, reopen and use Close; focus returns
   to Menu and scrolling resumes. Reopen and resize to 1024px: the drawer closes,
   page scroll unlocks and focus moves to the brand.
3. Select Products from the drawer, then use Back and Forward. Confirm dismissal,
   the current link, correct sticky theme and restored page position. Repeat
   with Open demo (expect `/app`) and Back. On desktop visit Products, Explore
   and About using the header; confirm the highlighted link on each.
4. Open `/products?preview=1`, Tab to Skip to content and press Enter:
   verify the URL keeps its query and adds `#main`, and focus lands on main.
   Follow the FAQ link to `/#faq`; then open `/docs#data` directly and via
   Explore. Check headings clear the sticky header, including after Back.
5. Check app, documentation and privacy destinations from the footer/closing
   action; visit an unknown URL and use Return home. To exercise the public
   error boundary in a local-only run, temporarily throw in a marketing page:
   check both recovery actions, remove the injected error and verify retry
   renders the page again. Do not commit the temporary error.

## Task 04 · FIN shared UI

Implementation and automated checks complete. Task 03 production build and
server startup in the actual `fin` directory were confirmed by the developer;
the earlier Windows cache EPERM was resolved for that build. No Task 03 browser
or production specimen HTTP result was supplied. Task 04 does not replace the
design system or change public/workspace pages.

- [Shared UI](../fin/src/components/ui): Button and LinkButton support primary,
  secondary, soft, ghost and destructive variants; compact, small, default
  and hero sizes; hover, pressed, focus-visible, disabled and busy states.
  Busy keeps the label and dimensions, announces progress, and uses native
  disabling or removes the link destination to block repeat activation.
- Field and Input associate labels, help and validation errors and support
  native disabled/read-only input states. Badge and live Status offer neutral,
  info, success, warning and error tones. Card, Skeleton, EmptyState and
  ErrorState support loading and recovery without simulator logic.
- Tabs use a single tab stop, Left/Right wrapping, Home/End, linked panels and
  automatic activation. Accordion uses native disclosure. Tooltip opens on
  hover/focus, stays hoverable and dismisses with Escape. Dialog and Drawer
  share a native modal and inherit the nearest launcher's theme through
  the body portal. Native modal behavior contains interaction and handles
  Escape; explicit close returns focus and releases scroll lock.
- [Primitive styles](../fin/src/styles/ui.css) use existing semantic tokens,
  focus rings and motion timing, and respect reduced motion. No new dependencies
  and no global client wrapper. The [development specimen](../fin/src/app/dev/specimen)
  covers both themes, a nested light portal, progress, disabled actions,
  and a long error with an unbroken reference.

### Task 04 verification

- **PASS** `npm.cmd run typecheck`; `npm.cmd test` (4 existing content
  tests; non-failing Node module-type warning).
- **PASS** source lint and full ESLint with
  `--ignore-pattern '.next.quarantine-*/**' --ignore-pattern '.next.task03-audit/**'`.
  Unfiltered lint picked up old generated copies and failed; no config or
  generated files were changed.
- **PASS** standalone Node/TypeScript smoke checks: React static markup
  contained both themes, tablists, inactive busy links, input help/error
  associations, tooltip descriptions, loading status and error alert. The
  specimen page called `notFound()` before importing fixture content in
  production, test and unset environments, and rendered in development.
  These checks did not run a Next server or exercise browser interactions.

### Manual verification in the developer environment

1. Open `/dev/specimen` on the development server at 320px and desktop widths.
   Compare light, dark and nested light; check focus rings, contrast, action
   variants, and that the long error wraps without horizontal scrolling.
2. Test Tab/Shift+Tab, Left/Right/Home/End on tabs, Space/Enter on disclosure,
   and pointer/focus/Escape on the tooltip. Open each modal, check initial
   focus, focus containment and background scroll lock, then close with Escape,
   Close and Done; confirm focus returns and scrolling resumes.
3. Use “Set loading,” try to activate “Preview receipt” repeatedly, then
   use “Finish loading” and confirm it can activate again without changing width.
   Check live progress and input error descriptions with a screen reader,
   and overlay/skeleton behavior with reduced motion enabled.
4. After a fresh Task 04 production build, request `/dev/specimen` on the
   production server. Expect not-found UI/HTTP 404 with no specimen copy;
   verify `/` still renders normally. Task 04 build, production HTTP, browser,
   contrast measurements and assistive-technology checks remain unverified.
   No Next build/dev/start or cache changes were performed for this task.

## Task 02 · FIN app foundation — complete

Next: Task 03, not started. Preserved the initialized Next.js project, strict
TypeScript, alias, npm lockfile and Tailwind loader. No dependency changes.

- [App routes and layouts](../fin/src/app): replaced the starter homepage
  with six public and five workspace server-rendered outlines. Added shared
  navigation, skip links, demo boundary notice and recovery. Mode and range
  selections render from the URL. Workspace pages are noindex.
- [Typed content](../fin/src/content): site identity, site URL/contact fields,
  route and navigation registry, FAQ and evidence. Publication-aware lookup
  suppresses drafts and pending evidence. URL and contacts are unset rather
  than invented. No env values or secrets enter shared content.
- [Styles](../fin/src/styles) use a runtime copy of the supplied tokens.
  Compact navigation wraps at this stage; drawers, high-fidelity layouts,
  charts and transaction controls are not part of these outlines.
- [Test suite](../fin/test/content.test.ts) uses Node's built-in test runner
  and native TypeScript stripping (verified on Node 24.21.0). Strict typecheck
  and test scripts are in [package.json](../fin/package.json).

### Cache diagnosis and recovery

Task 01's sandbox build could not connect its Tailwind worker over loopback
(EACCES). The chunk that then failed to unlink (EPERM) was owned by
CodexSandboxOffline, with inherited access for that account but only read/write
access for the general Users group, without delete. No running Node process
was observed at diagnosis. Renamed the old cache to the ignored
`.next.task01-cache` with approval and ran builds as the normal user.
Both clean and repeat builds passed in place. No ACLs, system security
settings or external paths changed. The old cache remains quarantined.

### Verification

Commands ran in the actual `fin` project, using Windows `npm.cmd`.

| State | Check | Result |
|---|---|---|
| PASS | `npm.cmd run lint` | ESLint completed cleanly |
| PASS | `npm.cmd run typecheck` | Strict TypeScript completed cleanly |
| PASS | `npm.cmd test` | Four tests: uniqueness, references, route coverage, draft/missing lookup and invalid destinations. Node emitted a non-failing module-type warning. |
| PASS | `npm.cmd run build` | In-place clean and repeat Turbopack builds; all 11 public/workspace URLs emitted |
| PASS | Production server HTTP smoke | 11 pages returned 200 with one H1 each; representative anchor markup and selected query states verified; unknown path returned 404 |
| FAIL | Prior Task 01 in-place build | EPERM on old cache, resolved by quarantine and rebuild |
| BLOCKED | Turbopack build inside restricted sandbox | Local worker loopback denied in Task 01; normal-user build passed |
| UNTESTED | Browser visual, keyboard and simulation behavior | HTTP checks only; no responsive captures or later-stage interactions |

Outstanding inputs: deployment URL, contacts, hosting privacy details, approved
product artwork and local brand fonts.

## Task 01 · Historical baseline

Task 01 complete · FIN only · Forest Ledger (working name), English LTR.
Next: 02, not started. Changes: this baseline and [responsive wireframes](wireframes.md).
No runtime, dependency, scaffold or design changes. The two plan copies match
for [01](../fin/frontend-plan/tasks/01.md), [CORE](../fin/frontend-plan/CORE.md)
and [FIN](../fin/frontend-plan/FIN.md).

## Existing baseline

App root: fin, npm lockfile, Next.js 16.5.3 App Router, React/DOM 19.3.1,
strict TypeScript 5 (ES2017 target, @/* → src/*), Tailwind 4.3.3 via
Turbopack CSS loader, ESLint 10 with Next rules. English root layout,
starter metadata, Google Geist/Mono via next/font, starter light/dark CSS.
Only / exists as authored UI. Starter favicon and file, globe, next,
vercel and window SVGs are not product evidence. No FIN features or integrations.

Starter outbound links (not product contracts): Templates →
https://vercel.com/templates?framework=next.js&utm_source=create-next-app&utm_medium=appdir-template-tw&utm_campaign=create-next-app ;
Learning → https://nextjs.org/learn?utm_source=create-next-app&utm_medium=appdir-template-tw&utm_campaign=create-next-app ;
Deploy Now → https://vercel.com/new?utm_source=create-next-app&utm_medium=appdir-template-tw&utm_campaign=create-next-app ;
Documentation → https://nextjs.org/docs?utm_source=create-next-app&utm_medium=appdir-template-tw&utm_campaign=create-next-app .
Inventory only; no external navigation or deployment.

## URL compatibility and acceptance map

Keep /; all other entries are planned additions, not redirects or live routes.
Each row is a design check, not a browser test. Exact fragment and query
variants are in the [navigation trace](wireframes.md#navigation-and-recovery-trace).

| URL | Entry | Primary exit or result | Success condition |
|---|---|---|---|
| / | Direct, brand or workspace exit | /app | Visitor recognizes simulated funds and opens overview |
| /products | Header or hero | /app/earn?mode=deposit | Before/after reconciles and deposit is selected |
| /explore | Header or performance | /app/explore | Comparable dates and index basis visible before entering analysis |
| /about | Header | /docs | Scope and evidence policy lead to mechanics |
| /docs | About or footer | /app | Reader can locate rounding, failures and reset before opening demo |
| /privacy | Footer | / | Reader distinguishes browser state from hosting unknowns and returns |
| /app | Open demo or rail | /app/earn?mode=deposit | Holdings visible and deposit starts |
| /app/portfolio | Overview, showcase or receipt | /app/earn?mode=withdraw | Position and activity inspectable, withdrawal selected |
| /app/earn | Rail, products, portfolio or analysis | /app/portfolio#activity | Confirmed attempt changes balances once and receipt is findable |
| /app/explore | Public comparison or rail | /app/earn | Range survives reload and table matches chart |
| /app/settings | Rail or recovery link | Apply in place, then /app | Selected scenario is reflected; confirmed reset restores seed |

## Architecture decisions for subsequent work

- Retain fin/src/app root layout. Server pages under (marketing) own public
  sections and IDs; move the starter root rather than register two / pages.
  (workspace)/app owns the explicit prefix, shell and smallest shared
  simulation provider. Route groups add no URL segments.
- Keep navigation and copy in content, pure helpers in lib, reusable primitives
  in components/ui independent of features. Compose layout, marketing, charts
  and dashboard from props. Deep Forest & Copper via supplied semantic tokens;
  no runtime imports from the planning folder. Interactive leaves only on client.
- features/simulation owns fixtures, reducer, provider and selectors; staking
  owns parsing, quotes, review and receipt; portfolio owns positions, activity
  and series. Provider completes pending attempts across workspace navigation;
  recheck version, connection and balance at commit, deduplicate confirmed IDs.
  Reload reseeds. No real funds, chain, wallet, auth or account storage.
  Keep drafts out of URLs and logs.
- FIN synthetic fixture only: four-place bigint DEMO. Available/staked/rewards
  100.0000/25.0000/1.2500 → deposit 10.2500 → 89.7500/35.2500/1.2500;
  reverse withdrawal restores seed. Separate illustrative index: ≥366 daily
  UTC observations, common dates, base 100 at first common valid point per
  window, gaps not extrapolated. Label examples at use, not investment evidence.

## Verification and gaps

- From fin (Node 24.21.0, npm 11.19.0): npm run lint and
  npx --no-install tsc --noEmit --incremental false passed. No test or
  typecheck script, test suite or FIN runtime to exercise.
- npm run build: sandbox blocked Tailwind worker loopback (EACCES); outside
  sandbox the existing .next cache failed to unlink a chunk (EPERM).
  Clean temporary source/config copy using installed dependencies passed
  production build and static generation (/ and framework /_not-found).
  Nested lockfile warning specific to that copy; copy removed. In-place
  cache permissions remain unresolved.
- Reviewed 11 planned routes at three widths for entry, exit and success.
  Markdown handoff only; browser captures and interaction checks await UI.
  Proposed fragment names, mode fallback and default range documented in trace.
- No approved product art, local brand fonts, external claims, hosting
  privacy details or final brand confirmation supplied. Suppress unsupported
  claims. ES2017 target does not support bigint literals; address compatibility
  when implementing simulation, not in this baseline.
