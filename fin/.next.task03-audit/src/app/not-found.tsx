import Link from "next/link";
import { destinations } from "@/content/routes";

export default function NotFound() {
  return (
    <main className="site-container page-outline">
      <h1>Page not found</h1>
      <p>This address does not match a Forest Ledger page.</p>
      <Link href={destinations.home.path}>{destinations.home.label}</Link>
    </main>
  );
}
