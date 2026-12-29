import { notFound } from "next/navigation";
import { RouteOutline } from "@/components/layout/route-outline";
import { resolveRoute } from "@/content/resolve";
import { SiteLinks } from "@/components/layout/site-links";
import { rangeNav } from "@/content/navigation";
import { ranges } from "@/content/routes";

const route = resolveRoute("/app/explore");
export const metadata = { title: route?.title };

export default async function Page({ searchParams }: { searchParams: Promise<{ range?: string | string[] }> }) {
  if (!route) notFound();
  const { range } = await searchParams;
  const selected = ranges.find((option) => option === range) ?? ranges[0];
  return (
    <RouteOutline route={route}>
      <p>Comparison window: {selected}</p>
      <SiteLinks label="Choose comparison window" links={rangeNav} current={`/app/explore?range=${selected}`} />
    </RouteOutline>
  );
}
