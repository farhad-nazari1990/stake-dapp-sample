import { notFound } from "next/navigation";
import { Section } from "@/components/layout/section";
import { HomeSections } from "@/components/marketing/home-sections";
import { Hero } from "@/components/marketing/hero";
import { EvidenceStrip } from "@/components/marketing/evidence-strip";
import { LinkButton } from "@/components/ui/button";
import { href } from "@/content/navigation";
import { resolveRoute } from "@/content/resolve";
import { site } from "@/content/site";

const route = resolveRoute("/");

export default function Page() {
  if (!route) notFound();
  return (
    <>
      <Hero route={route} />
      <EvidenceStrip />
      <HomeSections />
      <Section className="marketing-closing home-closing" theme="dark" spacing="compact" aria-labelledby="closing-title">
        <div>
          <h2 id="closing-title">Try the simulation</h2>
          <p className="body-large">{site.description}</p>
        </div>
        <LinkButton href={href(route.primary)}>{route.primary.label}</LinkButton>
      </Section>
    </>
  );
}
