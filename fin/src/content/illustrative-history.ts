import type { Series } from "../features/portfolio/series.ts";

// Fixed UTC leap year; two invented cycles, unrelated to account balances.
export function illustrativeHistory(): readonly [Series, Series] {
  function sample(step: bigint, cycle: bigint): Series {
    return Array.from({ length: 366 }, (_, index) => {
      const n = BigInt(index);
      const phase = n % (cycle * BigInt(2));
      const wave = phase > cycle ? cycle * BigInt(2) - phase : phase;
      return {
        date: new Date(Date.UTC(2024, 0, index + 1)).toISOString().slice(0, 10),
        value: BigInt(10000) + n * step + wave * BigInt(13),
      };
    });
  }
  return [sample(BigInt(2), BigInt(17)), sample(BigInt(1), BigInt(11))];
}
