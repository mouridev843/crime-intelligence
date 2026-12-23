import type { SearchParams, View } from "@/features/filters/filters";
import type { ClusterAnalysis } from "@/lib/api";

export const LAYERS = [
  { value: "density", label: "Par km²" },
  { value: "count", label: "Nombre" },
  { value: "hexagons", label: "Mailles" },
  { value: "clusters", label: "Regroupements" },
] as const;
export type Layer = (typeof LAYERS)[number]["value"];

export const SIDES = [250, 500, 1000] as const;

export type Method = ClusterAnalysis["method"];
export const METHODS: { value: Method; label: string }[] = [
  { value: "dbscan", label: "DBSCAN" },
  { value: "hdbscan", label: "HDBSCAN" },
  { value: "kde", label: "KDE" },
];

export type MapSettings = { layer: Layer; side: number; method: Method };

/** Un réglage inconnu dans l'URL revient à sa valeur par défaut. */
export function readSettings(params: SearchParams): MapSettings {
  return {
    layer: LAYERS.find(({ value }) => value === params.layer)?.value ?? "density",
    side: SIDES.find((side) => String(side) === params.side) ?? 500,
    method: METHODS.find(({ value }) => value === params.method)?.value ?? "dbscan",
  };
}

/** Seuls les réglages utiles à la couche affichée figurent dans l'URL. */
export function mapView({ layer, side, method }: MapSettings): View {
  const settings: Record<string, string> = { layer };
  if (layer === "hexagons") settings.side = String(side);
  if (layer === "clusters") settings.method = method;
  return { path: "/carte", settings };
}
