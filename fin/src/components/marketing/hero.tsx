import Image from "next/image";
import Link from "next/link";
import { Container } from "@/components/layout/container";
import { homeHeaderSentinelId } from "@/components/layout/marketing";
import { LinkButton } from "@/components/ui/button";
import { href, publicPageNav } from "@/content/navigation";
import type { Route } from "@/content/routes";
import { site } from "@/content/site";

const products = publicPageNav.find(({ path }) => path === "/products");

export function Hero({ route }: { route: Pick<Route, "title" | "intro" | "primary"> }) {
  const [opening, ending] = route.title.split("stake");

  return (
    <section className="home-hero" id={homeHeaderSentinelId} data-theme="dark" aria-labelledby="hero-title">
      <div className="hero-art" aria-hidden="true">
        <Image src="/images/hero/balance-trays.svg" alt="" width={1600} height={900}
          unoptimized loading="eager" />
      </div>
      <Container className="responsive-grid hero-grid">
        <div className="hero-copy">
          <p className="type-eyebrow">{site.simulationNotice}</p>
          <h1 id="hero-title">
            {opening}<em className="editorial-emphasis">stake</em>{ending}
          </h1>
          <p className="body-large">{route.intro}</p>
          <div className="hero-actions">
            <LinkButton href={href(route.primary)} size="hero">{route.primary.label}</LinkButton>
            {products && <Link href={href(products)}>{products.label}</Link>}
          </div>
        </div>
      </Container>
    </section>
  );
}
