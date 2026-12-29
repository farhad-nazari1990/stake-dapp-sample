"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef } from "react";
import { LinkButton } from "@/components/ui/button";
import { Drawer } from "@/components/ui/dialog";
import { publicPageNav } from "@/content/navigation";
import { destinations } from "@/content/routes";
import { site } from "@/content/site";
import { Container } from "./container";
import { SiteLinks } from "./site-links";

export function SiteHeader({ sentinelId }: { sentinelId: string }) {
  const pathname = usePathname();
  const isHome = pathname === destinations.home.path;
  const header = useRef<HTMLElement>(null);
  const brand = useRef<HTMLAnchorElement>(null);
  const mobilePanel = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    mobilePanel.current?.close();
  }, [pathname]);

  useEffect(() => {
    const desktop = window.matchMedia("(min-width: 64rem)");
    function closeOnDesktop(event: MediaQueryListEvent) {
      if (event.matches) mobilePanel.current?.close();
    }
    desktop.addEventListener("change", closeOnDesktop);
    return () => desktop.removeEventListener("change", closeOnDesktop);
  }, []);

  useEffect(() => {
    const element = header.current;
    if (!isHome || !element) return;
    const sentinel = document.getElementById(sentinelId);
    if (!sentinel || !("IntersectionObserver" in window)) return;

    let observer: IntersectionObserver | undefined;
    const observe = (headerHeight: number) => {
      observer?.disconnect();
      observer = new IntersectionObserver(([entry], source) => {
        if (observer === source && entry?.rootBounds) {
          const pastIntro = !entry.isIntersecting && entry.boundingClientRect.bottom <= entry.rootBounds.top;
          element.dataset.theme = pastIntro ? "light" : "dark";
        }
      }, { rootMargin: `-${headerHeight}px 0px 0px 0px` });
      observer.observe(sentinel);
    };

    const resize = new ResizeObserver(() => observe(element.offsetHeight));
    resize.observe(element);
    return () => {
      resize.disconnect();
      observer?.disconnect();
      observer = undefined;
    };
  }, [isHome, sentinelId]);

  function closeMobile() {
    mobilePanel.current?.close();
  }

  return (
    <header className="marketing-header" ref={header} data-theme={isHome ? "dark" : "light"}>
      <Container className="marketing-header-row">
        <Link href={destinations.home.path} ref={brand} className="marketing-brand"
          aria-label={site.brand} aria-current={isHome ? "page" : undefined}>
          <span className="marketing-brand-full">{site.brand}</span>
          <span className="marketing-brand-short">{site.shortBrand}</span>
        </Link>
        <SiteLinks label="Main navigation" links={publicPageNav} current={pathname} className="marketing-desktop-nav" />
        <LinkButton href={destinations.demo.path} size="small" className="marketing-demo">{destinations.demo.label}</LinkButton>
        <div className="marketing-mobile-trigger">
          <Drawer trigger="Menu" triggerVariant="secondary" title="Main menu"
            surfaceTheme="light" panelRef={mobilePanel} fallbackFocus={brand}>
            <div className="marketing-mobile-nav">
              <SiteLinks label="Mobile navigation" links={publicPageNav} current={pathname} onNavigate={closeMobile} />
              <LinkButton href={destinations.demo.path} onNavigate={closeMobile}>{destinations.demo.label}</LinkButton>
            </div>
          </Drawer>
        </div>
      </Container>
    </header>
  );
}
