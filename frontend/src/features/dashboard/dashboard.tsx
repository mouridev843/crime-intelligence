import { RankingTable } from "@/components/ranking-table";
import { Section } from "@/components/section";
import { FilteredPage } from "@/features/filters/filtered-page";
import { toggleHref, type SearchParams, type View } from "@/features/filters/filters";
import {
  getAreas, getCategories, getMonthly, getSummary, type Filters, type Metadata,
} from "@/lib/api";
import { formatChange, formatCount, formatDecimal, formatPercent } from "@/lib/format";

import { Headline } from "./headline";
import { MonthlySection } from "./monthly-section";

const VIEW: View = { path: "/" };

export function Dashboard({ searchParams }: { searchParams: Promise<SearchParams> }) {
  return (
    <FilteredPage view={VIEW} searchParams={searchParams}>
      {(filters, metadata) => <Statistics filters={filters} metadata={metadata} />}
    </FilteredPage>
  );
}

async function Statistics({ filters, metadata }: { filters: Filters; metadata: Metadata }) {
  const { summary, categories, monthly, areas } = await loadStatistics(filters);

  return (
    <>
      <Headline summary={summary} areas={areas} filters={filters} metadata={metadata} />
      <MonthlySection months={monthly} />
      <div className="grid gap-12 lg:grid-cols-2">
        <Section title="Catégories" note="L'évolution compare les moyennes quotidiennes à celles de l'année précédente.">
          <RankingTable
            heading="Catégorie"
            valueHeading="Incidents"
            detailHeadings={["Part", "Évolution"]}
            selected={filters.category}
            rows={categories.map((item) => ({
              code: item.code,
              label: item.label,
              href: toggleHref(VIEW, filters, "category", item.code),
              value: item.incidents,
              display: formatCount(item.incidents),
              details: [formatPercent(item.share_pct), formatChange(item.change_pct)],
            }))}
          />
        </Section>
        <Section title="Départements" note="Un grand département compte plus d'incidents à densité égale. Les incidents sans position sont exclus.">
          <RankingTable
            heading="Département"
            valueHeading="Incidents"
            detailHeadings={["km²", "Par km²"]}
            selected={filters.department}
            rows={areas.departments.map((item) => ({
              code: item.code,
              label: item.name,
              href: toggleHref(VIEW, filters, "department", item.code),
              value: item.incidents,
              display: formatCount(item.incidents),
              details: [formatDecimal(item.area_km2), formatDecimal(item.per_km2)],
            }))}
          />
        </Section>
      </div>
      <Method populationYear={areas.regions[0]?.population_year} />
    </>
  );
}

async function loadStatistics(filters: Filters) {
  const [summary, categories, monthly, areas] = await Promise.all([
    getSummary(filters), getCategories(filters), getMonthly(filters), getAreas(filters),
  ]);
  return { summary, categories, monthly, areas };
}

function Method({ populationYear }: { populationYear?: number }) {
  return (
    <section className="border-t pt-6 text-sm text-muted-foreground">
      <h2 className="font-semibold text-foreground">Lire ces chiffres avec prudence</h2>
      <ul className="mt-2 max-w-prose list-disc space-y-1 pl-5">
        <li>Un incident enregistré n&apos;est pas un incident survenu : le sous-signalement et la présence policière influencent les données.</li>
        <li>Un nombre élevé ne suffit pas à qualifier une zone de dangereuse.</li>
        <li>Les effectifs de 1 à 4 sont masqués et notés « &lt; 5 ».</li>
        {populationYear && <li>Le taux par habitant utilise la population de {populationYear}, quelle que soit la période, et exclut les incidents sans position.</li>}
      </ul>
      <p className="mt-4">Limites administratives : gouvernement du Sénégal, OCHA. Population : ANSD, OCHA. CC BY-IGO.</p>
    </section>
  );
}
