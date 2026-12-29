import Link from "next/link";
import { LinkButton } from "@/components/ui/button";
import { publicPageNav, footerResourceNav } from "@/content/navigation";
import { destinations } from "@/content/routes";
import { site } from "@/content/site";
import { Container } from "./container";
import { SiteLinks } from "./site-links";

export function SiteFooter() {
  return (
    <footer className="marketing-footer">
      <Container className="marketing-footer-grid responsive-grid">
        <div className="marketing-footer-brand">
          <Link href={destinations.home.path} className="marketing-brand">{site.brand}</Link>
          <p className="type-caption">{site.simulationNotice}</p>
          <LinkButton href={destinations.demo.path} variant="secondary" size="small">{destinations.demo.label}</LinkButton>
        </div>
        <SiteLinks label="Footer pages" links={publicPageNav} className="marketing-footer-pages" />
        <SiteLinks label="Documentation and privacy" links={footerResourceNav} className="marketing-footer-resources" />
      </Container>
    </footer>
  );
}
