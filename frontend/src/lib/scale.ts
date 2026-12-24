/** Dégradé d'une seule teinte, du plus clair (faible) au plus foncé (élevé). */
const RAMP = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"];

/** `to` est exclu ; null signifie « et plus ». */
export type ColorClass = { from: number; to: number | null; color: string };

/** Graduations rondes (pas de 1, 2 ou 5 × 10ⁿ), de zéro jusqu'au-dessus du maximum. */
export function roundTicks(max: number): number[] {
  if (max <= 0) return [0, 1];
  const magnitude = 10 ** Math.floor(Math.log10(max / 4));
  const step = [1, 2, 5, 10].map((factor) => factor * magnitude).find((s) => max / s <= 5)!;
  const count = Math.ceil(max / step);
  return Array.from({ length: count + 1 }, (_, index) => Number((index * step).toPrecision(12)));
}

/** Graduations rondes qui couvrent un intervalle contenant zéro. */
export function spanTicks(low: number, high: number): number[] {
  const step = roundTicks(high - low)[1];
  const first = Math.floor(low / step);
  const last = Math.ceil(high / step);
  return Array.from({ length: last - first + 1 }, (_, index) => (first + index) * step);
}

/** Classes d'égale largeur, adaptées aux valeurs présentes. */
export function evenClasses(values: number[]): ColorClass[] {
  return toClasses(roundTicks(Math.max(0, ...values)).slice(0, -1));
}

/** Une classe par seuil, la dernière restant ouverte. */
export function toClasses(thresholds: number[]): ColorClass[] {
  // Peu de classes : les teintes sont réparties sur tout le dégradé.
  const spread = (RAMP.length - 1) / Math.max(1, thresholds.length - 1);
  return thresholds.map((from, index) => ({
    from,
    to: thresholds[index + 1] ?? null,
    color: RAMP[Math.round(index * spread)],
  }));
}

export function colorOf(value: number, classes: ColorClass[]): string {
  return classes.findLast(({ from }) => value >= from)?.color ?? RAMP[0];
}
