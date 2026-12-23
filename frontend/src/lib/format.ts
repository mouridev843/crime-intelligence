const integer = new Intl.NumberFormat("fr-FR", { maximumFractionDigits: 0 });
const decimal = new Intl.NumberFormat("fr-FR", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
});
const signedPercent = new Intl.NumberFormat("fr-FR", {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
  signDisplay: "exceptZero",
});

// Les dates de l'API sont des jours sans heure : l'UTC évite tout décalage.
const day = new Intl.DateTimeFormat("fr-FR", { dateStyle: "long", timeZone: "UTC" });
const month = new Intl.DateTimeFormat("fr-FR", {
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});
const shortMonth = new Intl.DateTimeFormat("fr-FR", { month: "short", timeZone: "UTC" });

/** L'API renvoie null pour un effectif de 1 à 4. */
export const formatCount = (value: number | null) =>
  value === null ? "< 5" : integer.format(value);
export const formatDecimal = (value: number | null) =>
  value === null ? "–" : decimal.format(value);
export const formatPercent = (value: number | null) =>
  value === null ? "–" : `${decimal.format(value)} %`;
export const formatChange = (value: number | null) =>
  value === null ? "–" : `${signedPercent.format(value)} %`;

export const formatDay = (value: string) => day.format(new Date(value));
export const formatMonth = (value: string) => month.format(new Date(value));
export const formatShortMonth = (value: string) => shortMonth.format(new Date(value));

/** « en 2025 » pour une année civile, sinon les deux bornes. */
export function formatPeriod(start: string, end: string): string {
  const year = start.slice(0, 4);
  return start === `${year}-01-01` && end === `${year}-12-31`
    ? `en ${year}`
    : `du ${formatDay(start)} au ${formatDay(end)}`;
}
