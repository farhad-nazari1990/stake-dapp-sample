import type { ComponentPropsWithRef, ReactNode } from "react";

type Tone = "neutral" | "success" | "warning" | "error" | "info";
type BadgeProps = ComponentPropsWithRef<"span"> & { tone?: Tone };

export function Badge({ tone = "neutral", className, ...props }: BadgeProps) {
  return <span {...props} className={["ui-badge", className].filter(Boolean).join(" ")} data-tone={tone} />;
}

export function Status({ tone = "neutral", className, children, ...props }: BadgeProps) {
  return (
    <span {...props} role="status" className={className}>
      {children != null && children !== "" && <Badge tone={tone}>{children}</Badge>}
    </span>
  );
}

export function Card({ className, ...props }: ComponentPropsWithRef<"div">) {
  return <div {...props} className={["ui-card", className].filter(Boolean).join(" ")} />;
}

export function Skeleton({ label = "Loading…" }: { label?: string }) {
  return (
    <div>
      <span className="sr-only" role="status">{label}</span>
      <div className="ui-skeleton" aria-hidden="true" />
    </div>
  );
}

type StateProps = {
  title: string;
  description: string;
  action?: ReactNode;
  heading?: "h2" | "h3" | "h4";
};

function State({ title, description, action, heading: Heading = "h3", error }: StateProps & { error?: boolean }) {
  return (
    <Card className="ui-state" data-error={error || undefined}>
      <div role={error ? "alert" : undefined}>
        <Heading>{title}</Heading>
        <p>{description}</p>
      </div>
      {action && <div>{action}</div>}
    </Card>
  );
}

export function EmptyState(props: StateProps) {
  return <State {...props} />;
}

export function ErrorState(props: StateProps) {
  return <State {...props} error />;
}
