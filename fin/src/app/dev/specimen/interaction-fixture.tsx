"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Status } from "@/components/ui/surfaces";

export function InteractionFixture() {
  const [busy, setBusy] = useState(false);
  const [count, setCount] = useState(0);

  return (
    <div className="grid gap-3">
      <div className="flex flex-wrap items-center gap-3">
        <Button busy={busy} busyLabel="Preview is loading" onClick={() => setCount((value) => value + 1)}>
          Preview receipt
        </Button>
        <Button variant="secondary" onClick={() => setBusy(!busy)}>
          {busy ? "Finish loading" : "Set loading"}
        </Button>
      </div>
      <Status tone="info">Preview activations: {count}</Status>
    </div>
  );
}
