"use client";

import { useEffect, useId, useRef, useState, type ComponentProps, type ReactNode, type RefObject } from "react";
import { createPortal } from "react-dom";
import { Button } from "./button";

type Theme = "light" | "dark";

let activeOverlays = 0;
let previousOverflow = "";

function lockScroll() {
  const root = document.documentElement;
  if (activeOverlays === 0) {
    previousOverflow = root.style.overflow;
    root.style.overflow = "hidden";
  }
  activeOverlays += 1;

  return () => {
    activeOverlays -= 1;
    if (activeOverlays === 0) root.style.overflow = previousOverflow;
  };
}

type DialogProps = {
  trigger: ReactNode;
  title: string;
  description?: string;
  closeLabel?: string;
  children: ReactNode;
};

type DrawerOptions = {
  triggerVariant?: ComponentProps<typeof Button>["variant"];
  surfaceTheme?: Theme;
  panelRef?: RefObject<HTMLDialogElement | null>;
  fallbackFocus?: RefObject<HTMLElement | null>;
};

function Overlay({ trigger, title, description, closeLabel = "Close", children, kind,
  triggerVariant, surfaceTheme, panelRef, fallbackFocus }: DialogProps & DrawerOptions & { kind: "dialog" | "drawer" }) {
  const [theme, setTheme] = useState<Theme | null>(null);
  const launcher = useRef<HTMLButtonElement>(null);
  const internalPanel = useRef<HTMLDialogElement>(null);
  const panel = panelRef ?? internalPanel;
  const id = useId();

  useEffect(() => {
    const dialog = panel.current;
    if (!theme || !dialog) return;
    if (!dialog.open) dialog.showModal();
    return lockScroll();
  }, [theme, panel]);

  return (
    <>
      <Button ref={launcher} variant={triggerVariant} aria-haspopup="dialog"
        aria-expanded={kind === "drawer" ? theme !== null : undefined}
        onClick={(event) => {
          const scope = event.currentTarget.closest<HTMLElement>("[data-theme]");
          setTheme(surfaceTheme ?? (scope?.dataset.theme === "dark" ? "dark" : "light"));
        }}>
        {trigger}
      </Button>
      {theme && createPortal(
        <dialog ref={panel} className="ui-overlay" data-kind={kind} data-theme={theme}
          aria-labelledby={`${id}-title`} aria-describedby={description ? `${id}-description` : undefined}
          onClose={() => {
            setTheme(null);
            const target = launcher.current?.getClientRects().length ? launcher.current : fallbackFocus?.current;
            target?.focus({ preventScroll: true });
          }}>
          <header className="ui-overlay-header">
            <h2 id={`${id}-title`}>{title}</h2>
            <Button variant="ghost" size="compact" onClick={() => panel.current?.close()}>{closeLabel}</Button>
          </header>
          {description && <p id={`${id}-description`}>{description}</p>}
          <div className="ui-overlay-content">{children}</div>
        </dialog>,
        document.body,
      )}
    </>
  );
}

export function Dialog(props: DialogProps) {
  return <Overlay {...props} kind="dialog" />;
}

export function Drawer(props: DialogProps & DrawerOptions) {
  return <Overlay {...props} kind="drawer" />;
}
