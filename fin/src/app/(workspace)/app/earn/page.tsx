import { notFound } from "next/navigation";
import { RouteOutline } from "@/components/layout/route-outline";
import { resolveRoute } from "@/content/resolve";
import { SiteLinks } from "@/components/layout/site-links";
import { modeNav } from "@/content/navigation";
import { modes } from "@/content/routes";

const route = resolveRoute("/app/earn");
export const metadata = { title: route?.title };

export default async function Page({ searchParams }: { searchParams: Promise<{ mode?: string | string[] }> }) {
  if (!route) notFound();
  const { mode } = await searchParams;
  const selected = modes.find((option) => option === mode) ?? modes[0];
  return (
    <RouteOutline route={route}>
      <p>Action: {selected}</p>
      <SiteLinks label="Choose action" links={modeNav} current={`/app/earn?mode=${selected}`} />
    </RouteOutline>
  );
}
