"use client";

import "leaflet/dist/leaflet.css";

import type { Geometry } from "geojson";
import { geoJSON } from "leaflet";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { GeoJSON, MapContainer, TileLayer, Tooltip, useMap } from "react-leaflet";

import type { ClusterAnalysis, HexagonGrid } from "@/lib/api";
import { colorOf, type ColorClass } from "@/lib/scale";

export type MapArea = {
  code: string;
  name: string;
  geometry: unknown;
  /** Valeur colorée ; null quand l'effectif est masqué. */
  value: number | null;
  details: string[];
  href: string;
};
type Props = {
  areas: MapArea[];
  hexagons: HexagonGrid["hexagons"] | null;
  clusters: ClusterAnalysis["clusters"] | null;
  classes: ColorClass[];
  selected?: string;
};

const INK = "#191919";
const CLUSTER = "#1b64be";

export function IncidentMap({ areas, hexagons, clusters, classes, selected }: Props) {
  // Sous une autre couche, les départements ne gardent que leur contour.
  const outlined = hexagons !== null || clusters !== null;
  const router = useRouter();

  // Au clavier, le choix d'un département se fait dans le tableau voisin : le
  // cadre de focus du navigateur autour des tracés est donc retiré.
  return (
    <MapContainer center={[14.75, -17.3]} zoom={11} scrollWheelZoom={false}
      className="isolate !bg-white h-[60vh] min-h-96 rounded-md border lg:h-[36rem] [&_path]:outline-none">
      <TileLayer className="grayscale" opacity={0.55} url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' />
      <FitToAreas areas={areas} selected={selected} />

      {areas.map((area) => (
        <GeoJSON key={`${area.code}-${outlined ? "outline" : "fill"}`} data={area.geometry as Geometry}
          interactive={!outlined}
          style={{
            color: INK,
            weight: area.code === selected ? 3 : 1,
            fillColor: area.value === null ? "#ffffff" : colorOf(area.value, classes),
            fillOpacity: outlined ? 0 : 0.75,
          }}
          eventHandlers={{ click: () => router.push(area.href, { scroll: false }) }}>
          {!outlined && (
            <Tooltip sticky>
              <strong>{area.name}</strong>
              {area.details.map((detail) => <div key={detail}>{detail}</div>)}
            </Tooltip>
          )}
        </GeoJSON>
      ))}

      {hexagons?.map(({ incidents, geometry }) => (
        <GeoJSON key={JSON.stringify(geometry)} data={geometry as unknown as Geometry}
          style={{ color: "#ffffff", weight: 1, fillColor: colorOf(incidents, classes), fillOpacity: 0.8 }}>
          <Tooltip sticky>{incidents.toLocaleString("fr-FR")} incidents</Tooltip>
        </GeoJSON>
      ))}

      {clusters?.map(({ rank, geometry }) => (
        <GeoJSON key={JSON.stringify([rank, geometry])} data={geometry as unknown as Geometry} interactive={false}
          style={{ color: CLUSTER, weight: 2, fillColor: CLUSTER, fillOpacity: 0.25 }}>
          <Tooltip permanent direction="center" opacity={1}
            className="!border-0 !bg-transparent !p-0 !text-sm !font-bold !shadow-none [text-shadow:0_0_3px_#fff,0_0_3px_#fff,0_0_3px_#fff]">
            {rank}
          </Tooltip>
        </GeoJSON>
      ))}
    </MapContainer>
  );
}

/** Cadre la carte sur le département choisi, sinon sur toute la zone. */
function FitToAreas({ areas, selected }: Pick<Props, "areas" | "selected">) {
  const map = useMap();
  useEffect(() => {
    const shown = areas.filter((area) => !selected || area.code === selected);
    const bounds = geoJSON(shown.map((area) => ({
      type: "Feature" as const, properties: {}, geometry: area.geometry as Geometry,
    }))).getBounds();
    if (bounds.isValid()) map.fitBounds(bounds, { padding: [16, 16] });
    // Les contours ne changent pas : seul un nouveau choix doit recadrer la carte.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, selected]);
  return null;
}
