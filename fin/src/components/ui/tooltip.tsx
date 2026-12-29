"use client";

import { useEffect, useId, useState, type ComponentProps } from "react";
import { Button } from "./button";

type TooltipProps = {
  text: string;
  trigger: ComponentProps<typeof Button>;
};

export function Tooltip({ text, trigger }: TooltipProps) {
  const id = useId();
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const [dismissed, setDismissed] = useState(false);
  const open = !dismissed && (hovered || focused);

  useEffect(() => {
    if (!open) return;
    function dismiss(event: KeyboardEvent) {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      event.preventDefault();
      setDismissed(true);
    }
    // Let a visible tooltip dismiss before an enclosing modal receives Escape.
    document.addEventListener("keydown", dismiss, true);
    return () => document.removeEventListener("keydown", dismiss, true);
  }, [open]);

  return (
    <span className="ui-tooltip"
      onPointerEnter={(event) => {
        if (event.pointerType === "touch") return;
        setHovered(true);
        setDismissed(false);
      }}
      onPointerLeave={() => setHovered(false)}
      onFocus={() => { setFocused(true); setDismissed(false); }}
      onBlur={() => setFocused(false)}>
      <Button {...trigger} aria-describedby={[trigger["aria-describedby"], id].filter(Boolean).join(" ")} />
      <span className="ui-tooltip-position" data-open={open || undefined}>
        <span className="ui-tooltip-text" role="tooltip" id={id}>{text}</span>
      </span>
    </span>
  );
}
