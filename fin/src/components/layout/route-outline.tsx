import Link from "next/link";
import type { ReactNode } from "react";
import { faq } from "@/content/faq";
import { href } from "@/content/navigation";
import { resolveEvidence, resolveFaq, resolveRoute, visibleNavigation } from "@/content/resolve";
import type { Route } from "@/content/routes";

export function RouteOutline({ route, children, hideIntro = false }: {
  route: Route;
  children?: ReactNode;
  hideIntro?: boolean;
}) {
  return (
    <article className="page-outline">
      {!hideIntro && (
        <>
          <h1>{route.title}</h1>
          <p>{route.intro}</p>
          {resolveRoute(route.primary.path) && (
            <Link className="primary-link" href={href(route.primary)}>{route.primary.label}</Link>
          )}
        </>
      )}
      {children}
      {route.path === "/docs" && (
        <nav aria-label="On this page">
          <ul className="site-links">
            {route.sections.map(({ id, heading }) => <li key={id}><Link href={`#${id}`}>{heading}</Link></li>)}
          </ul>
        </nav>
      )}
      {route.sections.map(({ heading, id, text, links }) => (
        <section key={id} id={id}>
          <h2>{heading}</h2>
          <p>{text}</p>
          {links && <ul className="site-links">
            {visibleNavigation(links).map((link) => <li key={href(link)}><Link href={href(link)}>{link.label}</Link></li>)}
          </ul>}
          {route.path === "/" && id === "faq" && (
            <dl>{faq.map(({ slug }) => {
              const item = resolveFaq(slug);
              return item && <div key={slug}><dt>{item.question}</dt><dd>{item.answer}</dd></div>;
            })}</dl>
          )}
        </section>
      ))}
      {route.evidence?.map((slug) => {
        const record = resolveEvidence(slug);
        return record && <p key={slug}><strong>{record.label}:</strong> {record.provenance} — {record.scope}</p>;
      })}
    </article>
  );
}
