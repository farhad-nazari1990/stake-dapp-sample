import type { ranges } from "../../content/routes.ts";
import { roundRatio } from "../../lib/format.ts";

export type Observation = Readonly<{ date: string; value: bigint | null }>;
export type Series = readonly Observation[];
export type Range = typeof ranges[number];
export type Row = { date: string; first: bigint | null; second: bigint | null };
export type Comparison = {
  rows: Row[];
  period: { start: string; end: string; first: bigint; second: bigint } | null;
};

const day = 86400000;
const base = BigInt(10000); // 100.00 index points
const iso = (time: number) => new Date(time).toISOString().slice(0, 10);

function utc(date: string) {
  const time = Date.parse(date + "T00:00:00Z");
  if (!Number.isFinite(time) || iso(time) !== date) throw new RangeError("Invalid UTC day");
  return time;
}

export function windowStart(end: string, range: Range) {
  const date = new Date(utc(end));
  const months = { "1M": 1, "3M": 3, "6M": 6, "1Y": 12 }[range];
  const target = date.getUTCMonth() - months;
  const last = new Date(Date.UTC(date.getUTCFullYear(), target + 1, 0));
  last.setUTCDate(Math.min(date.getUTCDate(), last.getUTCDate()));
  return iso(last.getTime());
}

function byDate(series: Series) {
  const map = new Map<string, bigint | null>();
  for (const { date, value } of series) {
    utc(date);
    if (map.has(date)) throw new RangeError("Duplicate UTC day");
    if (value !== null && (typeof value !== "bigint" || value < BigInt(0))) {
      throw new TypeError("Expected a nonnegative index observation or null");
    }
    map.set(date, value);
  }
  return map;
}

export function compareSeries(left: Series, right: Series, end: string, range: Range): Comparison {
  const first = byDate(left);
  const second = byDate(right);
  const stop = utc(end);
  const rows: Row[] = [];
  let origin: { date: string; a: bigint; b: bigint } | undefined;
  let period: Comparison["period"] = null;
  for (let time = utc(windowStart(end, range)); time <= stop; time += day) {
    const date = iso(time);
    const a = first.get(date) ?? null;
    const b = second.get(date) ?? null;
    if (!origin && a && b) origin = { date, a, b };
    const normalized = {
      date,
      first: origin && a !== null ? roundRatio(a * base, origin.a) : null,
      second: origin && b !== null ? roundRatio(b * base, origin.b) : null,
    };
    rows.push(normalized);
    if (origin && date !== origin.date && normalized.first !== null && normalized.second !== null) {
      period = { start: origin.date, end: date, first: normalized.first - base, second: normalized.second - base };
    }
  }
  return { rows: origin ? rows : [], period };
}
