import Link from "next/link";
import type { Metadata } from "next";
import type { ReactNode } from "react";
import { SiteLinks } from "@/components/layout/site-links";
import { workspaceNav } from "@/content/navigation";
import { destinations } from "@/content/routes";

export const metadata: Metadata = { robots: { index: false, follow: false } };

export default function WorkspaceLayout({ children }: { children: ReactNode }) {
  return (
    <div className="workspace">
      <a className="skip-link" href="#main">Skip to content</a>
      <header className="workspace-header header-row">
        <strong>Simulation · No real funds</strong>
        <Link href={destinations.home.path}>Exit demo</Link>
      </header>
      <aside className="workspace-nav">
        <SiteLinks label="Workspace navigation" links={workspaceNav} />
      </aside>
      <main id="main" tabIndex={-1}>
        <p>The demo is an outline. Once simulation is available, reloading will restart the scenario.</p>
        {children}
      </main>
    </div>
  );
}
