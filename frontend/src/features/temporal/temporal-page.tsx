import { FilteredPage } from "@/features/filters/filtered-page";
import { findLabel, type SearchParams, type View } from "@/features/filters/filters";
import { getTemporal, type Filters, type Metadata, type TemporalAnalysis } from "@/lib/api";
import { formatChange, formatCount, formatPeriod } from "@/lib/format";

import { ProfileSection } from "./profile-section";

const VIEW: View = { path: "/temps" };
const LONGEST_MONTH = 31;

export function TemporalPage({ searchParams }: { searchParams: Promise<SearchParams> }) {
  return (
    <FilteredPage view={VIEW} searchParams={searchParams}>
      {(filters, metadata) => <Profiles filters={filters} metadata={metadata} />}
    </FilteredPage>
  );
}

async function Profiles({ filters, metadata }: { filters: Filters; metadata: Metadata }) {
  const analysis = await getTemporal(filters);
  const scope = [
    findLabel(metadata.categories, filters.category) ?? "Toutes catégories",
    findLabel(metadata.departments, filters.department),
  ].filter(Boolean).join(" · ");
  const monthsSeenOnce = analysis.months.every(({ days }) => days <= LONGEST_MONTH);

  return (
    <>
      <section>
        <h1 className="text-lg font-semibold">Rythmes des incidents</h1>
        <p className="text-sm text-muted-foreground">
          {scope}, {formatPeriod(filters.start, filters.end)}, {formatCount(analysis.incidents)} incidents
        </p>
        <YearChange change={analysis.year_change} />
        <Legend />
      </section>
      <ProfileSection kind="hour" title="Heures" slots={analysis.hours}
        note="Écart de chaque heure à la moyenne des 24 heures, à l'heure de Dakar." />
      <div className="grid gap-12 lg:grid-cols-2">
        <ProfileSection kind="weekday" title="Jours de la semaine" slots={analysis.weekdays}
          note="Écart à la moyenne quotidienne de la période." />
        <ProfileSection kind="month" title="Mois" slots={analysis.months}
          note={monthsSeenOnce
            ? "Chaque mois n'est observé qu'une fois : un écart peut être ponctuel, pas saisonnier."
            : "Années réunies. Quelques années ne suffisent pas à établir une saison."} />
      </div>
      <Method />
    </>
  );
}

function YearChange({ change }: { change: TemporalAnalysis["year_change"] }) {
  if (!change) {
    return <p className="mt-4">Pas de comparaison possible avec l&apos;année précédente.</p>;
  }
  const { pct, low_pct, high_pct, is_distinct } = change.deviation;
  return (
    <p className="mt-4 max-w-prose">
      <strong className="font-semibold">
        {is_distinct
          ? `${formatChange(pct)} par jour en un an.`
          : "Pas d'évolution nette en un an."}
      </strong>{" "}
      <span className="text-muted-foreground">
        {is_distinct
          ? `La marge va de ${formatChange(low_pct)} à ${formatChange(high_pct)}.`
          : `L'écart mesuré, ${formatChange(pct)}, reste compatible avec le hasard : sa marge va de ${formatChange(low_pct)} à ${formatChange(high_pct)}.`}
      </span>
    </p>
  );
}

function Legend() {
  return (
    <ul className="mt-4 flex flex-wrap gap-x-5 gap-y-1 text-xs">
      <li className="flex items-center gap-1.5">
        <span aria-hidden className="size-3 rounded-xs bg-chart-1" /> Écart distinct du hasard
      </li>
      <li className="flex items-center gap-1.5">
        <span aria-hidden className="size-3 rounded-xs bg-input" /> Écart compatible avec le hasard
      </li>
      <li className="flex items-center gap-1.5">
        <span aria-hidden className="h-3 w-0.5 bg-foreground" /> Marge d&apos;erreur
      </li>
    </ul>
  );
}

function Method() {
  return (
    <section className="border-t pt-6 text-sm text-muted-foreground">
      <h2 className="font-semibold text-foreground">Lire ces écarts avec prudence</h2>
      <ul className="mt-2 max-w-prose list-disc space-y-1 pl-5">
        <li>Un écart gris n&apos;est pas une absence d&apos;écart : les données ne permettent pas de trancher.</li>
        <li>La marge s&apos;élargit avec le nombre de créneaux comparés et quand les incidents arrivent par vagues. Malgré cela, un graphique sans aucun rythme montre un écart bleu environ 1 fois sur 20.</li>
        <li>L&apos;heure enregistrée peut être celle de la déclaration, pas celle des faits.</li>
        <li>Ces profils décrivent le passé. Ils ne prédisent pas les incidents à venir.</li>
      </ul>
    </section>
  );
}
