"use client";

import { lazy, Suspense, useState } from "react";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/surfaces";
import type { InspectionPoint } from "./plot";

const Inspector = lazy(() => import("./inspector"));

export function Inspection({ points }: { points: InspectionPoint[] }) {
  const [active, setActive] = useState(false);
  return (
    <div className="index-controls">
      <Button variant="secondary" aria-expanded={active} onClick={() => setActive(!active)}>
        {active ? "Close inspection" : "Inspect dates"}
      </Button>
      {active && <Suspense fallback={<Skeleton label="Loading inspection" />}>
        <Inspector points={points} />
      </Suspense>}
    </div>
  );
}
