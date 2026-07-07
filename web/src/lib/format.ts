export function fmt(n: number, digits = 0): string {
  return n.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function compact(n: number): string {
  return new Intl.NumberFormat("en-US", {
    notation: "compact",
    maximumFractionDigits: 1,
  }).format(n);
}

export function pct(fraction: number, digits = 0): string {
  return `${(fraction * 100).toFixed(digits)}%`;
}

export function usd(n: number, digits = 2): string {
  return `$${n.toFixed(digits)}`;
}

/** GWh -> TWh when large, else GWh. */
export function energy(gwh: number): { value: string; unit: string } {
  if (Math.abs(gwh) >= 1000) {
    return { value: fmt(gwh / 1000, 1), unit: "TWh" };
  }
  return { value: fmt(gwh, 0), unit: "GWh" };
}

export function titleCase(s: string): string {
  return s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}
