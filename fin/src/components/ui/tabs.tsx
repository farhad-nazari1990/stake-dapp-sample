"use client";

import { useId, useRef, useState, type KeyboardEvent, type ReactNode } from "react";

type Tab = { id: string; label: string; panel: ReactNode };
type TabsProps = {
  label: string;
  items: readonly [Tab, ...Tab[]];
  defaultTab?: string;
};

export function Tabs({ label, items, defaultTab }: TabsProps) {
  const id = useId();
  const [selection, setSelection] = useState(defaultTab);
  const selected = items.find((item) => item.id === selection) ?? items[0];
  const buttons = useRef(new Map<string, HTMLButtonElement>());

  function navigate(event: KeyboardEvent<HTMLButtonElement>, index: number) {
    let next: number;
    switch (event.key) {
      case "ArrowLeft": next = (index - 1 + items.length) % items.length; break;
      case "ArrowRight": next = (index + 1) % items.length; break;
      case "Home": next = 0; break;
      case "End": next = items.length - 1; break;
      default: return;
    }
    event.preventDefault();
    buttons.current.get(items[next].id)?.focus();
  }

  return (
    <div className="ui-tabs">
      <div role="tablist" aria-label={label} className="ui-tablist">
        {items.map((item, index) => (
          <button key={item.id} type="button" role="tab" id={`${id}-tab-${index}`}
            aria-controls={`${id}-panel-${index}`} aria-selected={selected === item}
            tabIndex={selected === item ? 0 : -1}
            ref={(node) => {
              if (node) buttons.current.set(item.id, node);
              else buttons.current.delete(item.id);
            }}
            onKeyDown={(event) => navigate(event, index)}
            onFocus={() => setSelection(item.id)} onClick={() => setSelection(item.id)}>
            {item.label}
          </button>
        ))}
      </div>
      {items.map((item, index) => (
        <div key={item.id} id={`${id}-panel-${index}`} role="tabpanel" tabIndex={0}
          aria-labelledby={`${id}-tab-${index}`} hidden={selected !== item}>
          {item.panel}
        </div>
      ))}
    </div>
  );
}
