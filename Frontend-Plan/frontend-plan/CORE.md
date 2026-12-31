# Shared engineering contract

Use exactly one profile from FIN.md or B2B.md. The profile names, URLs, English copy and fixtures are design decisions for missing inputs. Preserve established product facts, working URLs, integrations and user edits in an existing repository. No production deployment, real transfers or sending external messages. Work in the current repo. Follow its instructions. Inspect only relevant code, use its package manager and lockfile, and implement the assigned task end to end. Do not regenerate unrelated pages or output whole files in chat. Record deviations and missing inputs in docs/frontend-status.md. Never claim checks you did not run.

## Ownership and dependency direction

Next.js App Router, strict TypeScript, Tailwind with semantic CSS variables, next/font, selected shadcn/ui source backed by Radix where useful, Lucide outlines. Choose compatible versions from repo, pin a lockfile for a new project. Prefer native controls and CSS. Recharts only for interactive analysis, loaded on demand. No default Redux, Zustand, Query, Web3 SDK, 3D engine, animation library, CMS or backend. Add a dependency only for a concrete unmet need. For a small contact form use native validation plus shared parsing. Keep installed equivalents if suitable.

    frontend-plan/                    portable brief, excluded from runtime
    src/
      app/
        layout.tsx                    html, lang=en, font variables, base metadata
        globals.css                   imports only + reset and base elements
        error.tsx | not-found.tsx     recovery and relevant navigation
        robots.ts | sitemap.ts | icon.svg
        (marketing)/layout.tsx        skip link, header, main, footer
        (marketing)/page.tsx          server composition, section IDs
        (marketing)/...               selected public routes only
        (workspace)/app/              FIN only, explicit URL prefix
          layout.tsx | page.tsx | loading.tsx | error.tsx
          portfolio/ | earn/ | explore/ | settings/
      styles/
        tokens.css | typography.css | layout.css | motion.css
      components/
        ui/                           button, link-button, input, field, badge, card,
                                      tabs, tooltip, accordion, drawer, dialog,
                                      skeleton, empty-state, error-state, status
        layout/                       container, section, site-header, mobile-nav,
                                      footer, workspace-shell, sidebar
        marketing/                    hero, evidence-strip, introduction, comparison,
                                      feature-showcase, trust-grid, faq, closing-cta
        charts/                       chart-frame, series-chart, data-table
        dashboard/                    metric, activity-list, amount-field
      content/                        site, navigation, home, faq, profile records
      features/                       domain modules specified in profile
      lib/                            format, links, metadata, validation
      assets/fonts/                   only for local licensed files
    public/images/                    hero, products, illustrations
    tests/                            unit, components, e2e, visual
    docs/                             frontend-status, wireframes, evidence, qa

Each route directory owns page.tsx. Use server pages to select content and compose sections. Sections consume props. Features own business rules and use UI and pure helpers. UI never imports features, routes or page copy. Keep one implementation of each primitive. No empty scaffolding. Keep client boundaries at interactive leaves or the smallest stateful provider. No browser globals during server render. Use stable IDs and deterministic initial markup. Route/search params own shareable selection, local state owns temporary edits, derived values stay derived. Back and Forward must restore selection. Keep user inputs out of URLs and logs.

## Visual specification

An original restrained editorial identity. One focal point per section. Large normal-weight headings, crisp product evidence, warm negative space. Avoid floating card walls, fake badges, neon, glow, grain over text, gradients on CTAs and decorative crypto coins. Copper roughly 5–10% visual weight. Use tokens.css as the canonical foundation. Map Tailwind and shadcn roles to it without overwriting it. Root light, local data-theme="dark" on forest sections. Scope portalled elements to their trigger theme. Explicitly reset inherited roles for light islands inside dark sections. Never put white on the copper primary. Use stronger semantic foregrounds where measured contrast requires it.

Type, mobile → desktop in px, implement in rem with fluid interpolation. Manrope display XL 44→84/1.05 tracking −.035em, L 40→64/1.1, H2 36→56/1.14 −.03em, H3 28→44/1.2, H4 24→32/1.25, feature 20→24/1.33 −.02em. Weight 400 or 500. Instrument Serif italic 400 −.015em for one short marketing phrase. Geist body large 18→20/1.5, body 16/24, label 14/20 medium, caption 12/16, uppercase eyebrow .08em. Tabular figures. No serif in controls or data. Self-host only used weights and scripts. Prefer next/font/local if files supplied. Preserve usable system fallbacks.

1440 reference, max 1200, narrow 1104, prose 640–720. Under 768 use 4 columns, 16 gaps and 20 sides. At 768 use 8 columns, 24 gaps and 24 sides. At 1024 use 12 columns. Check 320/480/640/768/1024/1280/1536 transitions. Section padding 64–80 mobile and 96–160 desktop, default 120. Heading to content 40–64. Use the 4px scale in tokens. Border first, forest shadows sparingly. Radius 8 tooltip, 12 app controls, 24 cards/dialogs, pill marketing CTA. Only interactive cards hover.

Header sticky 80 desktop and 64 mobile, 24–32 nav gaps, 44 CTA. Dark at homepage top, opaque light after hero, light on inner pages, solid mobile drawer. Anchor offsets account for header. Hero desktop target 760–840, min 680 with natural growth. Full forest base, image focus 75% center, forest overlay at 0/35/75/100% with opacity .98/.85/.25/0, left text ≤720, description ≤520. Mobile stack with top visual focus 65%, bottom forest fade, full-width action, no fixed crop of copy. Evidence panel 24 padding and radius, figures 32–40, labels 12–14. Use a solid fallback for translucent surfaces.

Button heights 32/40/48/56–64, horizontal padding 12/16/24/24–32. Aim for 44px hit areas even on compact controls. Inputs 44–48 high with 12–16 inset, visible labels and associated help. Use interactive border when the field needs an outline. Icons 14–16 inline, 16–20 action, 20 nav, 24 feature in 48–56 tile, 1.5–2 stroke. Focus visible immediately. Hover 120–160ms, tooltip 150–200, tabs 180–240, accordion/dialog 200–300, optional reveal 400–600, hero 500–800. Prefer opacity/transform. Never hide critical copy pending JS. Disable nonessential motion and chart animation for reduced motion.

## Evidence and verification

Each public claim has a source record with label, provenance, date when known, scope and approval. Suppress unsupported figures, partners, reviews, guarantees, audit and performance claims. Label synthetic data at point of use. No invented addresses, legal terms or contacts. Never ship a nonfunctional CTA. Provide explicit unavailable states or a working alternative. One h1 and main, keyboard paths, named controls, visible unobscured focus, escape and focus return, meaningful alt or empty decorative alt. WCAG 2.2 AA target, measured 4.5:1 normal, 3:1 large and applicable UI. No color-only meaning. Test both themes and actual overlays.

Every task ends with relevant checks and a short status entry listing changed scope, tests run, unresolved gaps and next task. Fix regressions before advancing. Keep response under 150 words unless troubleshooting requires more.
