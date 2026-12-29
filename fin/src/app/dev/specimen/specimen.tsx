import Link from "next/link";
import { Container } from "@/components/layout/container";
import { Section } from "@/components/layout/section";
import { PortalProbe } from "./portal-probe";
import { PrimitiveFixture } from "./primitive-fixture";
import { SeriesChart } from "@/components/charts/series-chart";
import { illustrativeHistory } from "@/content/illustrative-history";
import { compareSeries } from "@/features/portfolio/series";

export function Specimen() {
  const [first, second] = illustrativeHistory();
  const comparison = compareSeries(first, second.filter(({ date }) => date !== "2024-12-15"), "2024-12-31", "1M");
  return (
    <main>
      <Section theme="light" aria-labelledby="specimen-heading">
        <div className="section-stack">
          <h1 id="specimen-heading">See where your <em className="editorial-emphasis">stake</em> goes.</h1>
          <div className="responsive-grid" id="specimen-grid">
            <div className="col-span-4 lg:col-span-6">
              <p className="type-eyebrow">Typography</p>
              <p className="display-lg">Demo position</p>
              <p className="body-large">Follow a simulated deposit into activity history.</p>
              <p className="type-label">Available balance · DEMO</p>
              <p className="tabular-figures feature-heading" id="long-number">9,999,999,999,999,999,999.9999</p>
            </div>
            <div className="col-span-4 lg:col-span-6 rounded-panel border border-border bg-surface p-4 shadow-elevation-sm">
              <h2>Position details</h2>
              <h3>Activity history</h3>
              <h4>Latest receipt</h4>
              <p className="type-caption text-secondary">Fictional data. No funds move.</p>
              <PortalProbe label="Open light preview" />
            </div>
          </div>
          <PrimitiveFixture id="light-primitives" />
          <SeriesChart state="ready" data={comparison} interactive />
        </div>
      </Section>
      <Section theme="dark" spacing="spacious" width="narrow" aria-labelledby="dark-heading" id="dark-specimen">
        <div className="section-stack">
          <h2 id="dark-heading">Review a simulated deposit</h2>
          <div className="bg-surface text-foreground rounded-panel border border-border p-4" id="dark-utility">
            <p>Compare available and staked units.</p>
            <PortalProbe label="Open dark preview" />
          </div>
          <div data-theme="light" className="rounded-panel p-4" id="light-island">
            <h3>Receipt inside the dark section</h3>
            <p className="bg-surface text-foreground" id="island-utility">No transfer was made.</p>
            <PortalProbe label="Open nested light preview" />
          </div>
          <PrimitiveFixture id="dark-primitives" />
          <SeriesChart state="stale" data={comparison} />
          <SeriesChart state="loading" />
          <SeriesChart state="unavailable" />
          <SeriesChart state="error" />
          <SeriesChart state="ready" data={{ rows: [], period: null }} />
        </div>
      </Section>
      <Section spacing="compact" width="prose" aria-labelledby="measure-heading" id="measure-section">
        <h2 id="measure-heading">Prose measure</h2>
        <p>Short explanations are easier to read when lines are kept within a comfortable measure.</p>
      </Section>
      <Container><Link href="/">Return home</Link></Container>
    </main>
  );
}
