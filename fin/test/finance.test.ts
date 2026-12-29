import assert from "node:assert/strict";
import { test } from "node:test";
import { compactTotal, formatMinor, parseMinor, roundRatio } from "../src/lib/format.ts";
import { compareSeries, windowStart, type Series } from "../src/features/portfolio/series.ts";
import { illustrativeHistory } from "../src/content/illustrative-history.ts";
import { plotRows } from "../src/components/charts/plot.ts";
import { demoSnapshot } from "../src/content/demo-snapshot.ts";

test("minor units preserve cents, sign, tiny and arbitrarily large amounts", () => {
  assert.equal(parseMinor("100.0000", "DEMO"), demoSnapshot.available);
  assert.equal(parseMinor("-0.01", "USD"), BigInt(-1));
  assert.equal(parseMinor("0.0001", "DEMO"), BigInt(1));
  assert.equal(formatMinor(parseMinor("12345678901234567890.1234", "DEMO"), "DEMO"), "12,345,678,901,234,567,890.1234");
  for (const text of ["", " ", "1e3", "1.00001", "NaN", "1.", "1,000"]) {
    assert.equal(parseMinor(text, "DEMO"), null);
  }
  assert.equal(parseMinor("0.001", "USD"), null);
});

test("missing, zero, signed percentages, rounding and accessible compact totals", () => {
  assert.equal(formatMinor(null, "USD"), "—");
  assert.equal(formatMinor(BigInt(0), "USD", true), "$0.00");
  assert.equal(formatMinor(BigInt(-1), "percent", true), "−0.01%");
  assert.equal(formatMinor(BigInt(123), "percent", true), "+1.23%");
  assert.equal(roundRatio(BigInt(-5), BigInt(2)), BigInt(-3));
  assert.deepEqual(compactTotal(BigInt(123456789), "USD"), { short: "$1.2M", full: "$1,234,567.89" });
  assert.deepEqual(compactTotal(null, "DEMO"), { short: "—", full: "—" });
});

test("UTC windows clamp month ends and leap days", () => {
  assert.equal(windowStart("2024-03-31", "1M"), "2024-02-29");
  assert.equal(windowStart("2024-02-29", "1Y"), "2023-02-28");
  assert.equal(windowStart("2024-05-31", "3M"), "2024-02-29");
  assert.equal(windowStart("2024-12-31", "6M"), "2024-06-30");
  assert.throws(() => windowStart("2023-02-29", "1M"));
});

const observation = (day: number, value: number | null) => ({
  date: "2024-03-" + String(day).padStart(2, "0"), value: value === null ? null : BigInt(value),
});
const compare = (a: Series, b: Series) => compareSeries(a, b, "2024-03-05", "1M");

test("unsorted, mismatched and missing days retain calendar spacing and break paths", () => {
  const data = compare(
    [observation(5, 0), observation(1, 0), observation(2, 3), observation(3, null), observation(4, 4)],
    [observation(1, 8), observation(2, 8), observation(4, 6)],
  );
  assert.deepEqual(data.period, { start: "2024-03-02", end: "2024-03-04", first: BigInt(3333), second: BigInt(-2500) });
  const plot = plotRows(data.rows);
  assert.ok(plot);
  assert.equal(plot.first.match(/M/g)?.length, 2);
  assert.deepEqual(plot.points.slice(-5).map(point => point.labels), [
    ["—", "—"], ["100.00", "100.00"], ["—", "—"], ["133.33", "75.00"], ["0.00", "—"],
  ]);
  for (const width of [320, 768, 1440]) {
    const positions: number[] = plot.points.map(point => point.x * width / 100);
    assert.equal(positions[0], 0);
    assert.equal(positions.at(-1), width);
    assert.ok(positions.every((x, i) => !i || x > positions[i - 1]));
  }
});

test("no fabricated period for empty, disjoint, out-of-range, zero or single bases", () => {
  const a = [observation(1, 10)];
  for (const b of [[], [observation(2, 10)], [observation(1, 0)], [observation(6, 8)]]) {
    assert.deepEqual(compare(a, b), { rows: [], period: null });
  }
  assert.equal(compare(a, a).period, null);
  assert.equal(plotRows([]), null);
});

test("duplicates, negative observations and non-integer inputs are invalid", () => {
  const a = observation(1, 10);
  assert.throws(() => compare([a, a], []));
  assert.throws(() => compare([observation(2, -1)], []));
  assert.throws(() => compare([{ ...a, value: NaN as unknown as bigint }], []));
});

test("independent synthetic scenarios have identical deterministic daily coverage", () => {
  const pair = illustrativeHistory();
  assert.deepEqual(pair, illustrativeHistory());
  for (const series of pair) {
    assert.equal(series.length, 366);
    series.forEach(({ date, value }, i) => {
      assert.equal(Date.parse(date), Date.UTC(2024, 0, i + 1));
      assert.ok(value !== null && value > BigInt(0));
    });
  }
  const result = compareSeries(...pair, "2024-12-31", "1Y");
  assert.equal(result.period?.start, "2024-01-01");
  assert.equal(result.period?.end, "2024-12-31");
});
