// Exact, four-place DEMO units. This read-only example is not session state.
export const demoSnapshot = {
  available: BigInt(1_000_000),
  staked: BigInt(250_000),
  rewards: BigInt(12_500),
} as const;

export function formatSnapshotAmount(amount: bigint) {
  const digits = amount.toString().padStart(5, "0");
  return `${digits.slice(0, -4)}.${digits.slice(-4)}`;
}
