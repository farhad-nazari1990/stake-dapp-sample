import { notFound } from "next/navigation";
import { RouteOutline } from "@/components/layout/route-outline";
import { resolveRoute } from "@/content/resolve";

const route = resolveRoute("/app/portfolio");
export const metadata = { title: route?.title };

export default function Page() {
  if (!route) notFound();
  return <RouteOutline route={route} />;
}
