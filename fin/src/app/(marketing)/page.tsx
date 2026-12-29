import { notFound } from "next/navigation";
import { RouteOutline } from "@/components/layout/route-outline";
import { Section } from "@/components/layout/section";
import { Container } from "@/components/layout/container";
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
      <Container>
        <RouteOutline route={route} hideIntro />
        <Section className="marketing-closing" theme="dark" spacing="compact" aria-label="Demo">
          <p className="body-large">{site.description}</p>
          <LinkButton href={href(route.primary)}>{route.primary.label}</LinkButton>
        </Section>
      </Container>
    </>
  );
}
