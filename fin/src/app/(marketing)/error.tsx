"use client";

import { Card } from "@/components/ui/surfaces";
import { Button, LinkButton } from "@/components/ui/button";
import { destinations } from "@/content/routes";

export default function MarketingError({ retry }: { retry: () => void }) {
  return (
    <div className="page-outline">
      <Card className="ui-state" data-error>
        <div role="alert">
          <h1>This page could not load</h1>
          <p>Try again or return home.</p>
        </div>
        <div className="flex flex-wrap gap-3">
          <Button onClick={retry}>Try again</Button>
          <LinkButton href={destinations.home.path} variant="secondary">{destinations.home.label}</LinkButton>
        </div>
      </Card>
    </div>
  );
}
