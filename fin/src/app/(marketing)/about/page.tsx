import { notFound } from "next/navigation";
import { RouteOutline } from "@/components/layout/route-outline";
import { resolveRoute } from "@/content/resolve";

const route = resolveRoute("/about");
export const metadata = { title: route?.title };

export default function Page() {
  if (!route) notFound();
  return <RouteOutline route={route} />;
}
