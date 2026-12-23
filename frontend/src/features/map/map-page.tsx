import { RankingTable } from "@/components/ranking-table";
import { FilteredPage } from "@/features/filters/filtered-page";
import { toggleHref, type SearchParams } from "@/features/filters/filters";
import {
  getAreas, getContours, getHexagons, type Filters, type HexagonGrid, type Metadata,
} from "@/lib/api";
import { formatCount, formatDecimal } from "@/lib/format";
import { evenClasses, toClasses } from "@/lib/scale";

import { ClusterSection } from "./cluster-section";
import { Legend } from "./legend";
import { MapHeader } from "./map-header";
import { MapLoader } from "./map-loader";
import type { MapArea } from "./incident-map";
import { mapView, readSettings, type MapSettings } from "./settings";

// Seuils fixes : une couleur garde le même sens quand on change de filtre.
const HEXAGON_CLASSES = toClasses([5, 10, 25, 50, 100]);

export async function MapPage({ searchParams }: { searchParams: Promise<SearchParams> }) {
  const settings = readSettings(await searchParams);
  const Section = settings.layer === "clusters" ? ClusterSection : IncidentMapSection;
  return (
    <FilteredPage view={mapView(settings)} searchParams={searchParams}>
      {(filters, metadata) => (
        <Section settings={settings} filters={filters} metadata={metadata} />
      )}
    </FilteredPage>
  );
}

type SectionProps = { settings: MapSettings; filters: Filters; metadata: Metadata };

async function IncidentMapSection({ settings, filters, metadata }: SectionProps) {
  const { layer, side } = settings;
  const view = mapView(settings);
  const [contours, areas, grid] = await Promise.all([
    getContours(),
    getAreas(filters),
    layer === "hexagons" ? getHexagons(filters, side) : null,
  ]);
  const byCount = layer === "count";
  const departments = areas.departments
    .map((item) => ({ ...item, value: byCount ? item.incidents : item.per_km2 }))
    .sort((a, b) => (b.value ?? 0) - (a.value ?? 0));
  const classes = grid
    ? HEXAGON_CLASSES
    : evenClasses(departments.map((item) => item.value ?? 0));

  const mapAreas: MapArea[] = contours.map(({ code, name, geometry }) => {
    const department = departments.find((item) => item.code === code);
    return {
      code, name, geometry,
      value: department?.value ?? null,
      details: [
        `${formatCount(department?.incidents ?? null)} incidents`,
        `${formatDecimal(department?.per_km2 ?? null)} par km²`,
      ],
      href: toggleHref(view, filters, "department", code),
    };
  });

  return (
    <section>
      <MapHeader settings={settings} filters={filters} metadata={metadata}
        title={grid ? "Concentrations d'incidents" : byCount ? "Incidents par département" : "Incidents par km²"} />

      <div className="grid gap-8 lg:grid-cols-[1fr_18rem]">
        <div className="min-w-0">
          <MapLoader areas={mapAreas} hexagons={grid?.hexagons ?? null} clusters={null} classes={classes} selected={filters.department} />
          <Legend classes={classes} hasMasked={!grid && departments.some((item) => item.value === null)}
            unit={grid ? "incidents par maille" : byCount ? "incidents" : "incidents par km²"} />
          {grid && <GridNote grid={grid} />}
        </div>
        <div>
          <RankingTable
            heading="Département"
            valueHeading={byCount ? "Incidents" : "Par km²"}
            detailHeadings={[]}
            selected={filters.department}
            rows={departments.map((item) => ({
              code: item.code, label: item.name, value: item.value, details: [],
              display: byCount ? formatCount(item.incidents) : formatDecimal(item.per_km2),
              href: toggleHref(view, filters, "department", item.code),
            }))}
          />
          <p className="mt-6 text-sm text-muted-foreground">
            Une couleur foncée signale plus d&apos;incidents <em>enregistrés</em>, pas une zone
            dangereuse : la population, le passage et le signalement jouent aussi. Les incidents
            sans position ne figurent pas sur la carte.
          </p>
        </div>
      </div>
      <p className="mt-6 text-xs text-muted-foreground">
        Limites administratives : gouvernement du Sénégal, OCHA, CC BY-IGO.
      </p>
    </section>
  );
}

function GridNote({ grid }: { grid: HexagonGrid }) {
  const shown = grid.hexagons.reduce((total, { incidents }) => total + incidents, 0);
  return (
    <p className="mt-2 text-sm">
      {grid.hexagons.length === 0
        ? "Aucune maille n'atteint 5 incidents."
        : `${formatCount(shown)} incidents affichés, dans les mailles d'au moins 5 incidents.`}{" "}
      <span className="text-muted-foreground">
        Mailles de 1 à 4 incidents, masquées : {grid.masked_cells.toLocaleString("fr-FR")}.
        {grid.masked_cells > 0 && grid.side_m < 1000 && " Des mailles plus grandes en masquent moins."}
      </span>
    </p>
  );
}
