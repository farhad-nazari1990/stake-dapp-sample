type Unit = "DEMO" | "USD" | "percent" | "index";
const whole = new Intl.NumberFormat("en-US", { maximumFractionDigits: 0 });
const zero = BigInt(0);

export function parseMinor(text: string, unit: "DEMO" | "USD"): bigint | null {
  const places = unit === "DEMO" ? 4 : 2;
  if (typeof text !== "string" || !/^-?\d+(?:\.\d+)?$/.test(text)) return null;
  const [integer, fraction = ""] = text.split(".");
  if (fraction.length > places) return null;
  return BigInt(integer + fraction.padEnd(places, "0"));
}

// Nearest integer, ties away from zero. Only for display-scale ratios.
export function roundRatio(numerator: bigint, denominator: bigint): bigint {
  if (denominator <= zero) throw new RangeError("Positive denominator required");
  const magnitude = numerator < zero ? -numerator : numerator;
  const rounded = (magnitude + denominator / BigInt(2)) / denominator;
  return numerator < zero ? -rounded : rounded;
}

export function formatMinor(value: bigint | null, unit: Unit, signed = false): string {
  if (value === null) return "—";
  if (typeof value !== "bigint") throw new TypeError("Expected integer minor units");
  const places = unit === "DEMO" ? 4 : 2;
  const digits = (value < zero ? -value : value).toString().padStart(places + 1, "0");
  const sign = value < zero ? "−" : signed && value > zero ? "+" : "";
  const integer = whole.format(BigInt(digits.slice(0, -places)));
  return sign + (unit === "USD" ? "$" : "") + integer + "." + digits.slice(-places)
    + (unit === "percent" ? "%" : "");
}

export function compactTotal(value: bigint | null, unit: "USD" | "DEMO") {
  const suffix = unit === "DEMO" && value !== null ? " DEMO" : "";
  const full = formatMinor(value, unit) + suffix;
  if (value !== null) {
    const scale = BigInt(unit === "USD" ? 100 : 10000);
    const magnitude = value < zero ? -value : value;
    for (const [label, factor] of [["T", 1e12], ["B", 1e9], ["M", 1e6], ["K", 1e3]] as const) {
      const divisor = scale * BigInt(factor);
      if (magnitude < divisor) continue;
      const rounded = roundRatio(magnitude * BigInt(10), divisor);
      const digits = rounded.toString();
      const prefix = (value < zero ? "−" : "") + (unit === "USD" ? "$" : "");
      return { full, short: prefix + digits.slice(0, -1) + "." + digits.slice(-1) + label + suffix };
    }
  }
  return { full, short: full };
}
