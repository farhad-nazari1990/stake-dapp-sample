"use client";

import { useEffect, useRef, useState, type MouseEvent } from "react";
import { createPortal } from "react-dom";

type Theme = "light" | "dark";

function Preview({ theme, close }: { theme: Theme; close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  return (
    <dialog
      className="specimen-dialog"
      data-theme={theme}
      ref={dialog}
      onClose={close}
      aria-labelledby="preview-heading"
    >
      <h2 id="preview-heading">Simulated receipt</h2>
      <p className="tabular-figures">10.2500 DEMO</p>
      <form method="dialog"><button className="primary-link">Close preview</button></form>
    </dialog>
  );
}

export function PortalProbe({ label }: { label: string }) {
  const [theme, setTheme] = useState<Theme | null>(null);
  const trigger = useRef<HTMLButtonElement>(null);

  function open(event: MouseEvent<HTMLButtonElement>) {
    const scope = event.currentTarget.closest<HTMLElement>("[data-theme]");
    setTheme(scope?.dataset.theme === "dark" ? "dark" : "light");
  }

  return (
    <>
      <button ref={trigger} type="button" className="primary-link" aria-haspopup="dialog" onClick={open}>{label}</button>
      {theme && createPortal(<Preview theme={theme} close={() => {
        setTheme(null);
        trigger.current?.focus();
      }} />, document.body)}
    </>
  );
}
