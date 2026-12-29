import { formatMinor } from "../lib/format.ts";

export type AccountSnapshot = Readonly<Record<"available" | "staked" | "rewards", bigint>>;

// Exact, four-place DEMO units. This read-only example is not session state.
export const demoSnapshot: AccountSnapshot = {
  available: BigInt(1_000_000),
  staked: BigInt(250_000),
  rewards: BigInt(12_500),
} as const;

export function formatSnapshotAmount(amount: bigint) {
  return formatMinor(amount, "DEMO");
}
