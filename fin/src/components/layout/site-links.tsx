import Link from "next/link";
import { href } from "@/content/navigation";
import { visibleNavigation } from "@/content/resolve";
import type { Destination } from "@/content/routes";

export function SiteLinks({ label, links, current, className, onNavigate }: {
  label: string;
  links: readonly Destination[];
  current?: string;
  className?: string;
  onNavigate?: () => void;
}) {
  return (
    <nav aria-label={label} className={className}>
      <ul className="site-links">
        {visibleNavigation(links).map((link) => (
          <li key={href(link)}>
            <Link href={href(link)} onNavigate={onNavigate}
              aria-current={href(link) === current ? "page" : undefined}>{link.label}</Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
