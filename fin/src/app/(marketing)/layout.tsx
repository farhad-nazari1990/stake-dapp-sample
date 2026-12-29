import type { ReactNode } from "react";
import { SiteFooter } from "@/components/layout/site-footer";
import { SiteHeader } from "@/components/layout/site-header";
import { homeHeaderSentinelId } from "@/components/layout/marketing";

export default function MarketingLayout({ children }: { children: ReactNode }) {
  return (
    <div className="marketing-layout">
      <a className="skip-link marketing-skip-link" href="#main">Skip to content</a>
      <SiteHeader sentinelId={homeHeaderSentinelId} />
      <main className="site-container" id="main" tabIndex={-1}>{children}</main>
      <SiteFooter />
    </div>
  );
}
