# FIN · Staking product prototype

English LTR, working name Forest Ledger, replace centrally. Visitors evaluating a staking interface should understand the flow and try it without funds. This is a frontend simulation, with no chain calls, real wallets, signing, authentication or account storage. Persistent “Simulation · No real funds” inside workspace. Use fictional DEMO units. No indexable investment promises.

## Public routes and wireframes in reading order

- / — Evaluate → Open demo /app. Header Products, Explore, About, Open demo. Forest hero “See where your stake goes.” with “stake” italic, supporting line “Follow a simulated deposit from your available balance to your activity history.” Secondary text link /products. Bottom strip shows available, staked and rewards from one clearly marked example snapshot. Ivory introduction, centered 360px actual position preview with two small explanations each side (balance, units, activity, status). Forest 900 performance block 5/7 copy and simulated index chart linked to /explore. Limestone provenance band explains the scenario instead of invented customers. Ivory feature walkthrough in three steps. Forest 800 tabbed showcase Portfolio / Earn / Activity with matching read-only previews and deep links. Ivory connected 2×2 trust grid (simulation boundary, data origin, review, history), limestone FAQ on demo, fees, reset and limitations. Forest closing CTA and footer.
- /products — Understand → Try a deposit /app/earn?mode=deposit. Intro, deposit → review → receipt walkthrough, paired before/after balances from the same reducer, withdrawal constraints, limitations, FAQ link.
- /explore — Compare → Inspect scenario /app/explore. Public readable comparison, same dates and index basis, source, assumptions and limitations. No workspace chrome.
- /about — Establish provenance → Read documentation /docs. Project scope, what is simulated, evidence policy and links.
- /docs — Learn mechanics → Open demo. Anchored glossary, data definitions, rounding, examples, failure states, reload/reset behavior, limitations.
- /privacy — Explain actual browser state and external links. Return to /. Document observed implementation only and flag unknown hosting practices for review. No unsupported legal assurances.

## Workspace under (workspace)/app

Sidebar 264 wide, padding 24/16, nav rows 44 high with 4 gap, active forest-100/700. Top bar 68 with scenario status and exit to /. Main padding 24–32, 24–28 titles, 18–20 subheads. Below 1024 use a drawer and stacked panels, 16 mobile main inset. White cards on ivory. Shared layout provider persists across client navigation. A reload starts the original scenario. Explain this before actions.

- /app — Understand holdings → Simulate deposit. Account selector, available/staked/rewards, history chart, recent activity, empty start and links.
- /app/portfolio — Inspect → Withdraw /app/earn?mode=withdraw. Positions, accessible chart, #activity with status filter, receipt detail and empty results reset.
- /app/earn — Act → Review then confirm simulation. 57/43 decision summary and form, 24 gap, right panel max 440, 24 padding/radius, amount 32–40 on ivory, action 48–56. Mobile summary before form. Include unit, available, Max, fee, resulting balances and explicit simulated status.
- /app/explore — Investigate → Try scenario /app/earn. Series toggles, 1M/3M/6M/1Y, accessible data table, period comparison, method and source. Preserve range query on refresh.
- /app/settings — Reproduce states → Apply scenario. Select next outcome, connection/network and data availability, reset with confirmation. Make recovery reachable even in error states.

## State and test contract

features/simulation/{provider,reducer,fixtures,selectors}, features/staking/{parse,quote,panel,review,receipt}, features/portfolio/{positions,activity,series}. Pure snapshot {available,staked,rewards} in bigint with 4 decimal places. Seed 100.0000, 25.0000, 1.2500 DEMO. Rewards separate, zero simulated fee, no implied USD exchange. Keep chart as a separate illustrative historical index, independent of session balances. Deterministic daily UTC fixtures with common dates, at least 366 days. Normalize to 100 on first common valid observation of each window. Omit missing values and break paths. No extrapolation.

Data loading → ready | empty | unavailable | error with retry. Separate disconnected → connect demo → wrong network if configured → switch simulated network → ready. Edit → invalid or review → cancel or confirm → pending → confirmed | rejected | failed. Recheck balance, connection and snapshot version at commit. A stale review returns to edit with explanation. Lock duplicate submissions and settings changes while pending. Provider owns completion across routes. Only confirmed IDs move balances exactly once. Rejected/failed keep amount for retry with new attempt ID. No fake explorer links. Deposit 10.2500 produces 89.7500 and 35.2500. Withdrawing the same restores the seed balances. Test total conservation, Max, duplicate completion, overflow precision, stale events and reset.
