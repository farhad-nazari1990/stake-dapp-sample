import Link from "next/link";
import { href } from "@/content/navigation";
import { visibleNavigation } from "@/content/resolve";
import type { Destination } from "@/content/routes";

export function SiteLinks({ label, links, current }: {
  label: string;
  links: readonly Destination[];
  current?: string;
}) {
  return (
    <nav aria-label={label}>
      <ul className="site-links">
        {visibleNavigation(links).map((link) => (
          <li key={href(link)}>
            <Link href={href(link)} aria-current={href(link) === current ? "page" : undefined}>{link.label}</Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
