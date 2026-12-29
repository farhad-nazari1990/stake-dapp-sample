import type { Row } from "../../features/portfolio/series.ts";
import { formatMinor, roundRatio } from "../../lib/format.ts";

export function plotRows(rows: readonly Row[]) {
  const values = rows.flatMap(({ first, second }) => [first, second]).filter(value => value !== null);
  if (!values.length) return null;
  const low = values.reduce((a, b) => a < b ? a : b);
  const high = values.reduce((a, b) => a > b ? a : b);
  const padding = (high - low) / BigInt(10) + BigInt(1);
  const min = low > padding ? low - padding : BigInt(0);
  const max = high + padding;
  const scale = (value: bigint) => Number(roundRatio((max - value) * BigInt(100000), max - min)) / 1000;
  const points = rows.map(({ first, second, date }, index) => ({
    date,
    x: 100 * index / Math.max(1, rows.length - 1),
    first: first === null ? null : scale(first),
    second: second === null ? null : scale(second),
    labels: [formatMinor(first, "index"), formatMinor(second, "index")] as const,
  }));

  function line(key: "first" | "second") {
    return points.map((point, i) => {
      if (point[key] === null) return "";
      const command = points[i - 1]?.[key] == null ? "M" : "L";
      return command + point.x + " " + point[key];
    }).join(" ");
  }

  return { points, first: line("first"), second: line("second"),
    top: formatMinor(max, "index"), bottom: formatMinor(min, "index") };
}

export type InspectionPoint = Pick<NonNullable<ReturnType<typeof plotRows>>["points"][number], "date" | "labels" | "x">;
