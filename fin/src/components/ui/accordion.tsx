import type { ComponentPropsWithRef, ReactNode } from "react";

type AccordionProps = ComponentPropsWithRef<"details"> & { label: ReactNode };

export function Accordion({ label, className, children, ...props }: AccordionProps) {
  return (
    <details {...props} className={["ui-accordion", className].filter(Boolean).join(" ")}>
      <summary>{label}</summary>
      <div>{children}</div>
    </details>
  );
}
