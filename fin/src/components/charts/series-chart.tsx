import type { Comparison } from "@/features/portfolio/series";
import { formatMinor } from "@/lib/format";
import { EmptyState, ErrorState, Skeleton, Status } from "@/components/ui/surfaces";
import { Accordion } from "@/components/ui/accordion";
import { plotRows } from "./plot";
import { Inspection } from "./inspection";
import "./chart.css";

type ChartProps = { state: "loading" | "error" | "unavailable" }
  | { state: "ready" | "stale"; data: Comparison; interactive?: boolean };

export function SeriesChart(props: ChartProps) {
  if (props.state === "loading") return <div className="index-loading"><Skeleton label="Loading illustrative index" /></div>;
  if (props.state === "error") return <ErrorState title="Invalid series" description="Check the dates and observations before retrying." />;
  if (!("data" in props)) return <EmptyState title="Series unavailable" description="The source is unavailable. Try again later." />;

  const { rows, period } = props.data;
  const plot = plotRows(rows);
  if (!plot) return <EmptyState title="No comparable observations" description="Choose a window with a common positive starting value." />;
  const { points } = plot;
  const dates = points[0].date + " to " + points[points.length - 1].date + " UTC";
  return (
    <figure className="index-chart">
      <figcaption>
        <h3 className="feature-heading">Illustrative comparison · Index points</h3>
        {props.state === "stale" && <Status tone="warning">Stale sample</Status>}
        <p>{dates}</p>
        <p>{period
          ? `Change from ${period.start} to ${period.end}: A ${formatMinor(period.first, "percent", true)}, B ${formatMinor(period.second, "percent", true)}.`
          : "Not enough common observations to calculate a change."}</p>
      </figcaption>
      <div className="index-legend"><span>● A · Solid</span><span>■ B · Dashed</span></div>
      <div className="index-frame">
        <div className="index-scale" aria-hidden="true"><span>{plot.top}</span><span>{plot.bottom}</span></div>
        <div className="index-plot" aria-hidden="true">
          <svg width="100%" height="100%" viewBox="0 0 100 100" preserveAspectRatio="none">
            <path d="M0 0H100 M0 50H100 M0 100H100" stroke="var(--border-strong)" vectorEffect="non-scaling-stroke" />
            <path d={plot.first} stroke="var(--chart-1)" strokeWidth="2" vectorEffect="non-scaling-stroke" />
            <path d={plot.second} stroke="var(--chart-2)" strokeDasharray="6 4" strokeWidth="2" vectorEffect="non-scaling-stroke" />
          </svg>
          {(["first", "second"] as const).map(key => points.map((point, index) => {
            const y = point[key];
            if (y === null || (points[index - 1]?.[key] != null && points[index + 1]?.[key] != null)) return null;
            return <i key={key + point.date} data-series={key} style={{ left: point.x + "%", top: y + "%" }} />;
          }))}
        </div>
        {props.interactive && <Inspection points={points} />}
        <div className="index-dates" aria-hidden="true"><span>{points[0].date}</span><span>{points[points.length - 1].date}</span></div>
      </div>
      <p className="type-caption">Source: Forest Ledger synthetic scenarios A and B, not investment performance.
        Both start at 100 on the first shared positive day. Gaps and — mean no indexed observation.</p>
      <Accordion label="Daily index values">
        <div className="index-table" role="region" aria-label="Daily observations" tabIndex={0}>
          <table className="tabular-figures">
            <caption>Illustrative index points · {dates}</caption>
            <thead><tr><th scope="col">Date (UTC)</th><th scope="col">A</th><th scope="col">B</th></tr></thead>
            <tbody>{points.map(point => (
              <tr key={point.date}><th scope="row">{point.date}</th>
                <td>{point.labels[0]}</td><td>{point.labels[1]}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </Accordion>
    </figure>
  );
}
