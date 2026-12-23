import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table";
import { toggleHref } from "@/features/filters/filters";
import {
  getClusters, getContours, type ClusterAnalysis, type Filters, type Metadata,
} from "@/lib/api";
import { formatCount, formatDecimal } from "@/lib/format";

import { MapHeader } from "./map-header";
import { MapLoader } from "./map-loader";
import { mapView, type MapSettings, type Method } from "./settings";

const DESCRIPTIONS: Record<Method, string> = {
  dbscan: "DBSCAN relie les incidents qui ont assez de voisins dans un rayon fixe.",
  hdbscan: "HDBSCAN compare les densités entre elles, sans rayon fixe. Il inclut plus d'incidents dispersés autour des regroupements.",
  kde: "KDE lisse les incidents en une surface de densité, puis garde les zones au-dessus d'un seuil.",
};

type Props = { settings: MapSettings; filters: Filters; metadata: Metadata };

export async function ClusterSection({ settings, filters, metadata }: Props) {
  const [contours, analysis] = await Promise.all([
    getContours(),
    getClusters(filters, settings.method),
  ]);
  const areas = contours.map(({ code, name, geometry }) => ({
    code, name, geometry, value: null, details: [],
    href: toggleHref(mapView(settings), filters, "department", code),
  }));

  return (
    <section>
      <MapHeader title="Regroupements détectés" settings={settings} filters={filters} metadata={metadata} />
      <div className="grid gap-8 lg:grid-cols-[1fr_18rem]">
        <div className="min-w-0">
          <MapLoader areas={areas} hexagons={null} clusters={analysis.clusters} classes={[]} selected={filters.department} />
          <AnalysisNote analysis={analysis} />
        </div>
        <div>
          {analysis.clusters.length > 0 && <ClusterTable clusters={analysis.clusters} />}
          <div className="mt-6 grid gap-3 text-sm text-muted-foreground first:mt-0">
            <p>
              Un regroupement est une concentration d&apos;incidents <em>enregistrés</em>, pas une zone
              dangereuse : la population, le passage et le signalement jouent aussi.
            </p>
            <p>
              Chaque ellipse résume un regroupement et contient la plupart de ses incidents. Ce
              n&apos;est pas une frontière : elle peut déborder sur la mer ou un département voisin.
            </p>
            <p>
              Le résultat dépend de la méthode et de ses paramètres. Un regroupement que les trois
              méthodes trouvent est plus solide.
            </p>
          </div>
        </div>
      </div>
      <p className="mt-6 text-xs text-muted-foreground">
        Limites administratives : gouvernement du Sénégal, OCHA, CC BY-IGO.
      </p>
    </section>
  );
}

function AnalysisNote({ analysis }: { analysis: ClusterAnalysis }) {
  const { method, parameters, clusters, analyzed, excluded } = analysis;
  const grouped = clusters.reduce((total, { incidents }) => total + incidents, 0);
  return (
    <div className="mt-3 grid gap-2 text-sm">
      <p>
        {clusters.length === 0
          ? "Aucun regroupement ne se distingue du hasard avec ces filtres."
          : `${formatCount(grouped)} incidents regroupés sur ${formatCount(analyzed)} analysés.`}{" "}
        <span className="text-muted-foreground">
          Sans position exacte, donc ignorés : {formatCount(excluded)}.
        </span>
      </p>
      <p className="text-muted-foreground">{DESCRIPTIONS[method]}</p>
      <dl className="flex flex-wrap gap-x-6 gap-y-1">
        {parameters.map(({ label, value, unit }) => (
          <div key={label} className="flex gap-1.5">
            <dt className="text-muted-foreground">{label} :</dt>
            <dd>{value.toLocaleString("fr-FR")} {unit}</dd>
          </div>
        ))}
      </dl>
    </div>
  );
}

function ClusterTable({ clusters }: Pick<ClusterAnalysis, "clusters">) {
  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead className="pl-0">N°</TableHead>
          <TableHead className="text-right">Incidents</TableHead>
          <TableHead className="text-right">km²</TableHead>
          <TableHead className="pr-0 text-right">Densité</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody className="tabular-nums">
        {clusters.map((cluster) => (
          <TableRow key={cluster.rank}>
            <TableCell className="pl-0 font-medium">{cluster.rank}</TableCell>
            <TableCell className="text-right font-medium">{formatCount(cluster.incidents)}</TableCell>
            <TableCell className="text-right text-muted-foreground">{formatDecimal(cluster.area_km2)}</TableCell>
            <TableCell className="pr-0 text-right text-muted-foreground">× {formatDecimal(cluster.density_ratio)}</TableCell>
          </TableRow>
        ))}
      </TableBody>
      <caption className="mt-3 caption-bottom text-left text-xs text-muted-foreground">
        Surface de l&apos;ellipse, et densité par rapport à la moyenne de la zone étudiée.
      </caption>
    </Table>
  );
}
