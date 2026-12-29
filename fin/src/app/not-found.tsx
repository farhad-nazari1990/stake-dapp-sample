import { LinkButton } from "@/components/ui/button";
import { destinations } from "@/content/routes";
import { site } from "@/content/site";

export default function NotFound() {
  return (
    <main className="site-container page-outline">
      <h1>Page not found</h1>
      <p>This address does not match a {site.brand} page.</p>
      <LinkButton href={destinations.home.path}>{destinations.home.label}</LinkButton>
    </main>
  );
}
