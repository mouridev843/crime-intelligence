"use client";

import dynamic from "next/dynamic";
import { useLayoutEffect, useState, type ComponentProps } from "react";

const Placeholder = () => <div className="h-[60vh] min-h-96 rounded-md border bg-muted lg:h-[36rem]" />;

/** Leaflet a besoin du navigateur : il est exclu du rendu serveur. */
const IncidentMap = dynamic(() => import("./incident-map").then((module) => module.IncidentMap), {
  ssr: false,
  loading: Placeholder,
});

/**
 * Next.js garde les pages quittées en mémoire et relance leurs effets au retour, ce qu'une carte
 * Leaflet déjà détruite ne supporte pas : elle est donc démontée quand la page est masquée.
 */
export function MapLoader(props: ComponentProps<typeof IncidentMap>) {
  const [visible, setVisible] = useState(false);
  useLayoutEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setVisible(true);
    return () => setVisible(false);
  }, []);
  return visible ? <IncidentMap {...props} /> : <Placeholder />;
}
