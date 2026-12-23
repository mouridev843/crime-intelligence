import { findLabel } from "@/features/filters/filters";
import type { Areas, Filters, Metadata, Summary } from "@/lib/api";
import { formatChange, formatCount, formatDecimal, formatPeriod } from "@/lib/format";

type Props = { summary: Summary; areas: Areas; filters: Filters; metadata: Metadata };

export function Headline({ summary, areas, filters, metadata }: Props) {
  const scope = [
    findLabel(metadata.categories, filters.category),
    findLabel(metadata.departments, filters.department),
  ].filter(Boolean);
  const previous = summary.previous_period;

  return (
    <section className="grid gap-8 lg:grid-cols-[1fr_auto] lg:items-end">
      <div>
        <h1 className="text-pretty">
          <span className="block text-5xl font-semibold tracking-tight sm:text-6xl">
            {formatCount(summary.incidents)}
          </span>
          <span className="mt-2 block text-lg">
            incidents enregistrés {formatPeriod(filters.start, filters.end)}
            {scope.length > 0 && ` · ${scope.join(" · ")}`}
          </span>
        </h1>
        <p className="mt-1 text-muted-foreground">
          {previous && summary.change_pct !== null
            ? `${formatChange(summary.change_pct)} par jour en moyenne par rapport à la même période un an plus tôt.`
            : "Pas de comparaison possible avec l'année précédente."}
        </p>
      </div>
      <dl className="grid grid-cols-2 gap-x-8 gap-y-4 sm:grid-cols-4 lg:grid-cols-2 xl:grid-cols-4">
        <Figure label="Par jour" value={formatDecimal(summary.per_day)} />
        <Figure label="Un an plus tôt" value={previous ? formatCount(summary.previous_incidents) : "–"} />
        {/* Un incident sans position n'a pas de département, et le taux est régional. */}
        {!filters.department && (
          <Figure label="Sans position" value={formatCount(summary.unlocated)} />
        )}
        {!filters.department && areas.regions.map((region) => (
          <Figure key={region.code} label={`${region.name}, pour 100 000 hab. par an`}
            value={formatDecimal(region.yearly_per_100k)} />
        ))}
      </dl>
    </section>
  );
}

function Figure({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex max-w-36 flex-col-reverse justify-end border-l pl-3">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="text-xl font-medium">{value}</dd>
    </div>
  );
}
