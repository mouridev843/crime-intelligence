import type { TimeSlot } from "@/lib/api";

export type SlotKind = "hour" | "weekday" | "month";

const DAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"];
const MONTHS = [
  "janvier", "février", "mars", "avril", "mai", "juin",
  "juillet", "août", "septembre", "octobre", "novembre", "décembre",
];
const SHORT_MONTHS = [
  "janv.", "févr.", "mars", "avr.", "mai", "juin",
  "juil.", "août", "sept.", "oct.", "nov.", "déc.",
];

export function slotName(kind: SlotKind, key: number): string {
  if (kind === "hour") return `${key} h`;
  return kind === "weekday" ? DAYS[key - 1] : MONTHS[key - 1];
}

export function shortSlotName(kind: SlotKind, key: number): string {
  if (kind === "hour") return `${key} h`;
  return kind === "weekday" ? `${DAYS[key - 1].slice(0, 3)}.` : SHORT_MONTHS[key - 1];
}

/** Créneaux distincts d'un même côté de la moyenne : « 0 h, 17 h à 23 h ». */
export function listDistinct(kind: SlotKind, slots: TimeSlot[], side: "above" | "below"): string {
  const keys = slots
    .filter(({ deviation }) => deviation?.is_distinct && (deviation.pct > 0) === (side === "above"))
    .map(({ key }) => key);
  const runs: number[][] = [];
  for (const key of keys) {
    const run = runs.at(-1);
    if (run && run.at(-1) === key - 1) run.push(key);
    else runs.push([key]);
  }
  return runs
    .flatMap((run) => run.length > 2
      ? [`${slotName(kind, run[0])} à ${slotName(kind, run.at(-1)!)}`]
      : run.map((key) => slotName(kind, key)))
    .join(", ");
}
