import { Container } from "@/components/layout/container";
import { demoSnapshot, formatSnapshotAmount } from "@/content/demo-snapshot";

const metrics = [
  ["available", "Available"],
  ["staked", "Staked"],
  ["rewards", "Rewards"],
] as const;

export function EvidenceStrip() {
  return (
    <section className="home-evidence" aria-labelledby="snapshot-title">
      <Container>
        <div className="snapshot-panel">
          <h2 className="type-eyebrow" id="snapshot-title">Illustrative simulation snapshot</h2>
          <dl className="responsive-grid">
            {metrics.map(([key, label]) => (
              <div key={key} className="snapshot-metric">
                <dt className="type-label">{label}</dt>
                <dd className="tabular-figures">
                  {formatSnapshotAmount(demoSnapshot[key])} <span className="type-label">DEMO</span>
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </Container>
    </section>
  );
}
