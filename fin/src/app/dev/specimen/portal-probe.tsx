import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";

export function PortalProbe({ label }: { label: string }) {
  return (
    <Dialog trigger={label} title="Simulated receipt" description="Fictional data. No funds move.">
      <p className="tabular-figures">10.2500 DEMO</p>
      <form method="dialog" className="mt-4">
        <Button type="submit" variant="secondary">Done</Button>
      </form>
    </Dialog>
  );
}
