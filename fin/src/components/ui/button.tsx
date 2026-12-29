import Link from "next/link";
import type { ComponentPropsWithRef } from "react";

type ActionStyle = {
  variant?: "primary" | "secondary" | "soft" | "ghost" | "destructive";
  size?: "compact" | "small" | "default" | "hero";
  busy?: boolean;
  busyLabel?: string;
};

function BusyStatus({ message }: { message?: string }) {
  return <span className="sr-only" role="status">{message}</span>;
}

type ButtonProps = ActionStyle & ComponentPropsWithRef<"button">;

export function Button({
  variant = "primary", size = "default", busy = false, busyLabel = "Working…",
  disabled, type = "button", className, children, ...props
}: ButtonProps) {
  return (
    <>
      <button {...props} type={type} className={["ui-button", className].filter(Boolean).join(" ")}
        data-variant={variant} data-size={size} disabled={disabled || busy}
        aria-busy={busy || undefined}>
        {children}
      </button>
      <BusyStatus message={busy ? busyLabel : undefined} />
    </>
  );
}

type LinkButtonProps = ActionStyle & ComponentPropsWithRef<typeof Link> & { disabled?: boolean };

export function LinkButton({
  variant = "primary", size = "default", busy = false, busyLabel = "Loading…",
  disabled, className, children, ref, ...props
}: LinkButtonProps) {
  const style = {
    className: ["ui-button", className].filter(Boolean).join(" "),
    "data-variant": variant,
    "data-size": size,
  };

  return (
    <>
      {disabled || busy ? (
        <a {...style} ref={ref} role="link" aria-disabled="true" aria-busy={busy || undefined}
          aria-label={props["aria-label"]} aria-labelledby={props["aria-labelledby"]}
          aria-describedby={props["aria-describedby"]} aria-current={props["aria-current"]}
          id={props.id} title={props.title}>
          {children}
        </a>
      ) : (
        <Link {...props} {...style} ref={ref}>{children}</Link>
      )}
      <BusyStatus message={busy ? busyLabel : undefined} />
    </>
  );
}
