export function formatCompact(value, { maximumFractionDigits = 2 } = {}) {
  const numeric = Number(value);
  if (!Number.isFinite(numeric)) return "—";
  return new Intl.NumberFormat("en", {
    notation: "compact",
    maximumFractionDigits,
  }).format(numeric);
}
