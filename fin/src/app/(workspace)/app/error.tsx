"use client";

import Link from "next/link";
import { destinations } from "@/content/routes";

export default function WorkspaceError({ reset }: { reset: () => void }) {
  return (
    <section className="page-outline">
      <h1>The demo page could not load</h1>
      <p>Try again or leave the demo.</p>
      <button className="primary-link" type="button" onClick={reset}>Try again</button>
      <p><Link href={destinations.home.path}>Exit demo</Link></p>
    </section>
  );
}
