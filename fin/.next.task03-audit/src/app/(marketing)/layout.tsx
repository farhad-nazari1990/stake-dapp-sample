import Link from "next/link";
import type { ReactNode } from "react";
import { Container } from "@/components/layout/container";
import { SiteLinks } from "@/components/layout/site-links";
import { footerNav, publicNav } from "@/content/navigation";
import { destinations } from "@/content/routes";
import { site } from "@/content/site";

export default function MarketingLayout({ children }: { children: ReactNode }) {
  return (
    <>
      <a className="skip-link" href="#main">Skip to content</a>
      <header className="marketing-header">
        <Container className="header-row">
          <Link href={destinations.home.path}>{site.brand}</Link>
          <SiteLinks label="Main navigation" links={publicNav} />
        </Container>
      </header>
      <main className="site-container" id="main" tabIndex={-1}>{children}</main>
      <footer className="site-container site-footer">
        <SiteLinks label="Footer navigation" links={footerNav} />
      </footer>
    </>
  );
}
