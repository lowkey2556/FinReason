export const pct = (x: number, digits = 1) => `${(x * 100).toFixed(digits)}%`;
export const usd = (x: number) => (x < 0.01 ? `$${x.toFixed(4)}` : `$${x.toFixed(3)}`);
export const secs = (x: number) => (x < 10 ? `${x.toFixed(2)} s` : `${x.toFixed(1)} s`);

/** Indian digit grouping: 1234567.5 -> "12,34,567.5". */
export function inr(x: number): string {
  const [whole = "0", frac] = Math.abs(x)
    .toFixed(2)
    .replace(/\.?0+$/, "")
    .split(".");
  const last3 = whole.slice(-3);
  const rest = whole.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `${x < 0 ? "-" : ""}${rest ? `${rest},${last3}` : last3}${frac ? `.${frac}` : ""}`;
}

export const formatAnswer = (x: number, unit: string) =>
  unit === "INR" ? `Rs ${inr(x)}` : unit === "%" ? `${x}%` : unit === "days" ? `${x} days` : String(x);
