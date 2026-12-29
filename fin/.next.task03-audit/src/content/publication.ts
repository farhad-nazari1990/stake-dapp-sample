export type Publication = {
  slug: string;
  published: boolean;
};

export function resolvePublished<T extends Publication>(
  records: readonly T[],
  slug: string,
): T | undefined {
  return records.find((record) => record.published && record.slug === slug);
}
