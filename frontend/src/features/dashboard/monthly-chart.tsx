"use client";

import { CartesianGrid, Line, LineChart, XAxis, YAxis } from "recharts";

import {
  ChartContainer,
  ChartLegend,
  ChartLegendContent,
  ChartTooltip,
  type ChartConfig,
} from "@/components/ui/chart";
import type { MonthCount } from "@/lib/api";
import { formatCount, formatDecimal, formatMonth, formatShortMonth } from "@/lib/format";
import { roundTicks } from "@/lib/scale";

const config = {
  previous_per_day: { label: "Un an plus tôt", color: "var(--chart-2)" },
  per_day: { label: "Période choisie", color: "var(--chart-1)" },
} satisfies ChartConfig;

export function MonthlyChart({ months }: { months: MonthCount[] }) {
  const hasPrevious = months.some((item) => item.previous_per_day !== null);

  // Une valeur isolée entre deux mois masqués ne forme pas de ligne : il faut un point.
  const dot = months.length === 1 || months.some((item) => item.incidents === null) ? { r: 3 } : false;
  const ticks = roundTicks(
    Math.max(...months.flatMap((item) => [item.per_day ?? 0, item.previous_per_day ?? 0])),
  );

  return (
    <ChartContainer config={config} className="aspect-auto h-72 w-full">
      <LineChart data={months} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
        <CartesianGrid vertical={false} />
        <XAxis dataKey="month" tickFormatter={formatShortMonth} tickLine={false}
          axisLine={false} tickMargin={8} minTickGap={16} />
        <YAxis domain={[0, ticks[ticks.length - 1]]} ticks={ticks} width={40} tickLine={false}
          axisLine={false} tickFormatter={(value: number) => value.toLocaleString("fr-FR")} />
        {/* filterNull : un mois masqué garde son infobulle, qui indique « < 5 ». */}
        <ChartTooltip filterNull={false} content={({ active, label }) => {
          const item = months.find(({ month }) => month === label);
          return active && item ? <MonthTooltip item={item} hasPrevious={hasPrevious} /> : null;
        }} />
        {hasPrevious && <ChartLegend verticalAlign="top" content={<ChartLegendContent className="justify-start" />} />}
        {hasPrevious && (
          <Line dataKey="previous_per_day" stroke="var(--color-previous_per_day)" strokeWidth={2}
            dot={dot} isAnimationActive={false} />
        )}
        <Line dataKey="per_day" stroke="var(--color-per_day)" strokeWidth={2}
          dot={dot} activeDot={{ r: 4 }} isAnimationActive={false} />
      </LineChart>
    </ChartContainer>
  );
}

function MonthTooltip({ item, hasPrevious }: { item: MonthCount; hasPrevious: boolean }) {
  return (
    <div className="rounded-md border bg-background px-3 py-2 text-xs shadow-md">
      <p className="font-medium first-letter:uppercase">{formatMonth(item.month)}</p>
      <p>{formatDecimal(item.per_day)} par jour · {formatCount(item.incidents)} incidents</p>
      {hasPrevious && (
        <p className="text-muted-foreground">
          Un an plus tôt : {formatDecimal(item.previous_per_day)} par jour
        </p>
      )}
    </div>
  );
}
