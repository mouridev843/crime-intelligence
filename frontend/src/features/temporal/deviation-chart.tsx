"use client";

import { Bar, BarChart, CartesianGrid, Cell, ErrorBar, ReferenceLine, XAxis, YAxis } from "recharts";

import { ChartContainer, ChartTooltip } from "@/components/ui/chart";
import type { TimeSlot } from "@/lib/api";
import { formatChange, formatCount, formatDecimal } from "@/lib/format";
import { spanTicks } from "@/lib/scale";

import { shortSlotName, slotName, type SlotKind } from "./labels";

type Props = { kind: SlotKind; slots: TimeSlot[] };

/** Barres : écart à la moyenne. Traits : marge d'erreur. */
export function DeviationChart({ kind, slots }: Props) {
  const data = slots.map(({ key, deviation }) => ({
    key,
    pct: deviation?.pct ?? null,
    // Recharts attend des distances à la valeur, pas des bornes.
    margin: deviation ? [deviation.pct - deviation.low_pct, deviation.high_pct - deviation.pct] : [0, 0],
    distinct: deviation?.is_distinct ?? false,
  }));
  const ticks = spanTicks(
    Math.min(0, ...slots.map(({ deviation }) => deviation?.low_pct ?? 0)),
    Math.max(0, ...slots.map(({ deviation }) => deviation?.high_pct ?? 0)),
  ).filter((tick) => tick >= -100);
  // Un écart ne descend jamais sous -100 % ; une graduation plus basse n'aurait pas de sens.
  const lowest = Math.min(ticks[0], ...slots.map(({ deviation }) => deviation?.low_pct ?? 0));

  return (
    <ChartContainer config={{}} className="aspect-auto h-64 w-full">
      <BarChart data={data} margin={{ top: 8, right: 4, bottom: 0, left: 0 }}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="key" tickFormatter={(key: number) => shortSlotName(kind, key)}
          tickLine={false} axisLine={false} tickMargin={8} minTickGap={4} />
        <YAxis domain={[lowest, ticks[ticks.length - 1]]} ticks={ticks} width={60} tickLine={false}
          axisLine={false} tickFormatter={(value: number) => `${value > 0 ? "+" : ""}${value.toLocaleString("fr-FR")}\u00a0%`} />
        <ChartTooltip filterNull={false} cursor={{ fill: "var(--muted)" }} content={({ active, label }) => {
          const slot = slots.find(({ key }) => key === label);
          return active && slot ? <SlotTooltip kind={kind} slot={slot} /> : null;
        }} />
        <Bar dataKey="pct" maxBarSize={36} isAnimationActive={false}>
          {data.map(({ key, distinct }) => (
            <Cell key={key} fill={distinct ? "var(--chart-1)" : "var(--input)"} />
          ))}
          <ErrorBar dataKey="margin" direction="y" width={0} strokeWidth={1.5} stroke="var(--foreground)" isAnimationActive={false} />
        </Bar>
        <ReferenceLine y={0} stroke="var(--foreground)" />
      </BarChart>
    </ChartContainer>
  );
}

function SlotTooltip({ kind, slot }: { kind: SlotKind; slot: TimeSlot }) {
  const { deviation } = slot;
  return (
    <div className="rounded-md border bg-background px-3 py-2 text-xs shadow-md">
      <p className="font-medium first-letter:uppercase">{slotName(kind, slot.key)}</p>
      <p>{formatCount(slot.incidents)} incidents · {formatDecimal(slot.per_day)} par jour</p>
      {deviation && (
        <>
          <p>{formatChange(deviation.pct)} (de {formatChange(deviation.low_pct)} à {formatChange(deviation.high_pct)})</p>
          <p className="text-muted-foreground">
            {deviation.is_distinct ? "Écart distinct du hasard" : "Écart compatible avec le hasard"}
          </p>
        </>
      )}
    </div>
  );
}
