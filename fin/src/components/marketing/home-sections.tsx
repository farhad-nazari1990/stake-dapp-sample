import Link from "next/link";
import { SeriesChart } from "@/components/charts/series-chart";
import { Section } from "@/components/layout/section";
import { Accordion } from "@/components/ui/accordion";
import { Card } from "@/components/ui/surfaces";
import { Tabs } from "@/components/ui/tabs";
import { demoSnapshot, formatSnapshotAmount } from "@/content/demo-snapshot";
import { faq } from "@/content/faq";
import { illustrativeHistory } from "@/content/illustrative-history";
import { href } from "@/content/navigation";
import { resolveEvidence, resolveFaq, visibleNavigation } from "@/content/resolve";
import { homeSections } from "@/content/routes";
import { compareSeries, type Comparison } from "@/features/portfolio/series";

type PreviewValue = readonly [label: string, value: string];

const amount = (key: keyof typeof demoSnapshot) => formatSnapshotAmount(demoSnapshot[key]) + " DEMO";

const position = [
  ["Available", amount("available")],
  ["Staked", amount("staked")],
  ["Rewards", amount("rewards")],
] as const;

function Preview({ title, values }: { title: string; values: readonly PreviewValue[] }) {
  return (
    <Card className="home-preview">
      <p className="type-caption">Read-only simulation preview</p>
      <h3 className="feature-heading">{title}</h3>
      <dl>
        {values.map(([label, value]) => (
          <div key={label}><dt>{label}</dt><dd className="tabular-figures">{value}</dd></div>
        ))}
      </dl>
    </Card>
  );
}

function Introduction() {
  const { id, heading, text, links } = homeSections.introduction;
  return (
    <Section id={id} aria-labelledby="introduction-title" className="home-narrative home-introduction">
      <header>
        <h2 id="introduction-title">{heading}</h2>
        <p>{text}</p>
      </header>
      <div className="responsive-grid introduction-grid">
        <dl>
          <div><dt>Available balance</dt><dd>Units that are not currently staked.</dd></div>
          <div><dt>DEMO units</dt><dd>Fictional units with no currency value.</dd></div>
        </dl>
        <Preview title="Example position" values={position} />
        <dl>
          <div><dt>Activity</dt><dd>A history of simulated actions.</dd></div>
          <div><dt>Status</dt><dd>Whether a simulated action has completed.</dd></div>
        </dl>
      </div>
      <Link href={href(links[0])}>{links[0].label}</Link>
    </Section>
  );
}

function Performance() {
  const { id, heading, text, links } = homeSections.performance;
  let comparison: Comparison | undefined;
  try {
    comparison = compareSeries(...illustrativeHistory(), "2024-12-31", "1M");
  } catch (error) {
    if (!(error instanceof RangeError || error instanceof TypeError)) throw error;
  }

  return (
    <Section id={id} aria-labelledby="performance-title" className="home-narrative home-performance" theme="dark">
      <div className="responsive-grid comparison-grid">
        <div className="narrative-copy">
          <h2 id="performance-title">{heading}</h2>
          <p>{text} Both synthetic series start at 100 on their first shared positive UTC date, so you can compare how they change over the same window.</p>
          <p>This example is not a forecast or a record of staking returns.</p>
          <Link href={href(links[0])}>{links[0].label}</Link>
        </div>
        <div>{comparison ? <SeriesChart state="ready" data={comparison} /> : <SeriesChart state="error" />}</div>
      </div>
    </Section>
  );
}

const steps = [
  { title: "Deposit", text: "Choose an amount from the available DEMO balance.",
    geometry: "M12 35l17-9 17 9-17 9z M12 35v7l17 9 17-9v-7 M50 26l16-8 18 9-17 9z M50 26v7l17 10 17-9v-7",
    accent: "M40 37l18-9m-8 0h8v5" },
  { title: "Review", text: "Compare the current and proposed balances before confirming.",
    geometry: "M12 38l22-11 22 11-22 11z M40 29l22-11 22 11-22 11z M34 49v7L12 45v-7 M62 40v7l22-11v-7",
    accent: "M52 28l6 3 12-7" },
  { title: "Receipt", text: "Use the activity history to see the outcome of a simulated action.",
    geometry: "M18 43l33-17 27 13-33 17z M18 36l33-17 27 13-33 17z M35 36l17-9 M43 40l14-7",
    accent: "M55 38l4 2 9-5" },
] as const;

function Walkthrough() {
  const { id, heading } = homeSections.walkthrough;
  return (
    <Section id={id} aria-labelledby="walkthrough-title" className="home-narrative">
      <h2 id="walkthrough-title">{heading}</h2>
      <ol className="responsive-grid walkthrough-grid">
        {steps.map(({ title, text, geometry, accent }) => (
          <li key={title}>
            <svg viewBox="0 0 96 72" width="96" height="72" fill="none" aria-hidden="true"
              strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d={geometry} stroke="var(--border-interactive)" />
              <path d={accent} stroke="var(--text-accent)" />
            </svg>
            <h3 className="feature-heading">{title}</h3>
            <p>{text}</p>
          </li>
        ))}
      </ol>
    </Section>
  );
}

function Showcase() {
  const { id, heading, text, links: [portfolio, earn, activity] } = homeSections.showcase;
  return (
    <Section id={id} aria-labelledby="showcase-title" className="home-narrative home-showcase" theme="dark">
      <header><h2 id="showcase-title">{heading}</h2><p>{text}</p></header>
      <Tabs label="Workspace previews" items={[
        { id: "portfolio", label: "Portfolio", panel: <>
          <Preview title="Example position" values={position} />
          <Link href={href(portfolio)}>Open portfolio</Link>
        </> },
        { id: "earn", label: "Earn", panel: <>
          <Preview title="Deposit review" values={[
            ["Available", amount("available")], ["Deposit amount", "Not entered"], ["Status", "Not submitted"],
          ]} />
          <Link href={href(earn)}>Open Earn</Link>
        </> },
        { id: "activity", label: "Activity", panel: <>
          <Preview title="Activity history" values={[
            ["Action", "None yet"], ["Amount", "—"], ["Status", "No receipt"],
          ]} />
          <Link href={href(activity)}>{activity.label}</Link>
        </> },
      ]} />
      <noscript><ul className="site-links">{visibleNavigation([portfolio, earn, activity]).map(link =>
        <li key={href(link)}><Link href={href(link)}>{link.label}</Link></li>
      )}</ul></noscript>
    </Section>
  );
}

export function HomeSections() {
  const scope = resolveEvidence("simulation-scope");
  const provenance = homeSections.provenance;
  const trust = homeSections.trust;
  const questions = homeSections.faq;
  const entries = faq.flatMap(({ slug }) => {
    const entry = resolveFaq(slug);
    return entry ? [entry] : [];
  });

  return (
    <>
      <Introduction />
      <Performance />
      <Section id={provenance.id} aria-labelledby="provenance-title" spacing="compact" className="home-narrative home-limestone">
        <div className="responsive-grid provenance-grid">
          <div className="narrative-copy">
            <h2 id="provenance-title">{provenance.heading}</h2>
            {scope && <p>{provenance.text}</p>}
          </div>
          <div className="narrative-copy">
            <p>The position preview shows example DEMO balances. The historical comparison uses separately generated daily observations; deposits do not affect it.</p>
            <Link href={href(provenance.links[0])}>{provenance.links[0].label}</Link>
          </div>
        </div>
      </Section>
      <Walkthrough />
      <Showcase />
      <Section id={trust.id} aria-labelledby="trust-title" className="home-narrative">
        <header><h2 id="trust-title">{trust.heading}</h2>{scope && <p>{trust.text}</p>}</header>
        {scope ? <div className="responsive-grid trust-grid">
          <div><h3 className="feature-heading">Simulation boundary</h3><p>{scope.scope}</p></div>
          <div><h3 className="feature-heading">Data origin</h3><p>Comparison scenarios are generated for this prototype, not sourced from a live market.</p></div>
          <div><h3 className="feature-heading">Review</h3><p>Review the amount and proposed balances before confirming a simulated action.</p></div>
          <div><h3 className="feature-heading">History</h3><p>A simulated receipt records the outcome, separate from the illustrative comparison chart.</p></div>
        </div> : <Link href={href(questions.links[0])}>{questions.links[0].label}</Link>}
      </Section>
      <Section id={questions.id} aria-labelledby="faq-title" className="home-narrative home-limestone">
        <div className="responsive-grid faq-grid">
          <h2 id="faq-title">{questions.heading}</h2>
          <div>
            {entries.map(entry => <Accordion key={entry.slug} label={entry.question}><p>{entry.answer}</p></Accordion>)}
            <Link href={href(questions.links[0])}>{questions.links[0].label}</Link>
          </div>
        </div>
      </Section>
    </>
  );
}
