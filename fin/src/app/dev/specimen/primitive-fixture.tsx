import { Accordion } from "@/components/ui/accordion";
import { Button, LinkButton } from "@/components/ui/button";
import { Drawer } from "@/components/ui/dialog";
import { Field, Input } from "@/components/ui/field";
import { Badge, Card, EmptyState, ErrorState, Skeleton, Status } from "@/components/ui/surfaces";
import { Tabs } from "@/components/ui/tabs";
import { Tooltip } from "@/components/ui/tooltip";
import { InteractionFixture } from "./interaction-fixture";

const variants = ["primary", "secondary", "soft", "ghost", "destructive"] as const;
const sizes = ["compact", "small", "default", "hero"] as const;

export function PrimitiveFixture({ id }: { id: string }) {
  return (
    <div className="grid min-w-0 gap-4" id={id}>
      <h3>Shared UI</h3>
      <Card className="grid gap-4">
        {sizes.map((size) => (
          <div key={size} className="flex flex-wrap items-center gap-3" role="group" aria-label={`${size} actions`}>
            {variants.map((variant) => (
              <Button key={variant} size={size} variant={variant}>{variant}</Button>
            ))}
          </div>
        ))}
        <div className="flex flex-wrap items-center gap-3">
          {variants.map((variant) => (
            <LinkButton key={variant} href="#measure-section" variant={variant}>{variant} link</LinkButton>
          ))}
          <Button disabled>Disabled button</Button>
          <LinkButton href="#measure-section" disabled>Disabled link</LinkButton>
          <LinkButton href="#measure-section" busy>Busy link</LinkButton>
        </div>
        <InteractionFixture />
      </Card>
      <Card className="grid gap-4">
        <Field label="Demo amount" help="Enter a value in DEMO units.">
          <Input inputMode="decimal" placeholder="0.0000" />
        </Field>
        <Field label="Invalid demo amount" help="Use at most four decimal places." error="Enter zero or a positive amount.">
          <Input inputMode="decimal" defaultValue="-12" />
        </Field>
        <Field label="Locked demo amount"><Input defaultValue="10.2500" disabled /></Field>
        <div className="flex flex-wrap items-center gap-2">
          <Badge>Demo</Badge>
          <Badge tone="success">Confirmed</Badge>
          <Badge tone="warning">Pending review</Badge>
          <Badge tone="error">Rejected</Badge>
          <Status tone="info">Preview only</Status>
        </div>
      </Card>
      <Card className="grid gap-4">
        <Tabs label="Preview panels" items={[
          { id: "portfolio", label: "Portfolio", panel: <p>Inspect fictional positions.</p> },
          { id: "earn", label: "Earn", panel: <p>Review a simulated deposit.</p> },
          { id: "activity", label: "Activity", panel: <LinkButton href="#measure-section" variant="soft">Read details</LinkButton> },
        ]} />
        <Accordion label="Where does the demo data come from?">
          <p>These values are fixtures. No live balances are used.</p>
        </Accordion>
        <div>
          <Tooltip text="DEMO is a fictional unit."
            trigger={{ children: "About DEMO", variant: "secondary", size: "small" }} />
        </div>
        <div>
          <Drawer trigger="Open activity drawer" title="Activity preview" description="No transfers were made.">
            <Accordion label="Receipt details"><p>This preview contains no account data.</p></Accordion>
            <form method="dialog" className="mt-4"><Button type="submit">Done</Button></form>
          </Drawer>
        </div>
      </Card>
      <Skeleton label="Loading receipt preview" />
      <EmptyState title="No activity yet" description="There are no receipts in this preview."
        action={<LinkButton href="#measure-section" variant="secondary">Read details</LinkButton>} />
      <ErrorState title="Receipt preview unavailable"
        description="The preview could not be loaded. You can still review the earlier entries and return to this panel when you are ready. Reference: DEMO-PREVIEW-UNAVAILABLE-WITH-A-LONG-UNBROKEN-REFERENCE-IDENTIFIER-1234567890."
        action={<LinkButton href="#measure-section" variant="secondary">Read details</LinkButton>} />
    </div>
  );
}
