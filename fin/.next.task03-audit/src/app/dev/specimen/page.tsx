import { notFound } from "next/navigation";

export default async function SpecimenPage() {
  if (process.env.NODE_ENV !== "development") notFound();

  const { Specimen } = await import("./specimen");
  return <Specimen />;
}
