"use client";

import dynamic from "next/dynamic";

/** Leaflet a besoin du navigateur : il est exclu du rendu serveur. */
export const MapLoader = dynamic(() => import("./incident-map").then((module) => module.IncidentMap), {
  ssr: false,
  loading: () => <div className="h-[60vh] min-h-96 rounded-md border bg-muted lg:h-[36rem]" />,
});
