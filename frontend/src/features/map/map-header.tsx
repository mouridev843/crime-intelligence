import Link from "next/link";

import { findLabel, viewHref } from "@/features/filters/filters";
import type { Filters, Metadata } from "@/lib/api";
import { formatCount, formatPeriod } from "@/lib/format";

import { LAYERS, mapView, METHODS, SIDES, type MapSettings } from "./settings";

type Props = { title: string; settings: MapSettings; filters: Filters; metadata: Metadata };

/** Titre de la carte et choix de la couche, avec les réglages propres à celle-ci. */
export function MapHeader({ title, settings, filters, metadata }: Props) {
  const scope = findLabel(metadata.categories, filters.category) ?? "Toutes catégories";
  const hrefWith = (change: Partial<MapSettings>) =>
    viewHref(mapView({ ...settings, ...change }), filters);

  return (
    <div className="mb-4 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-lg font-semibold">{title}</h1>
        <p className="text-sm text-muted-foreground">
          {scope}, {formatPeriod(filters.start, filters.end)}
        </p>
      </div>
      <div className="flex max-w-full flex-wrap gap-x-6 gap-y-2">
        {settings.layer === "hexagons" && (
          <Choice label="Côté des mailles" options={SIDES.map((side) => ({
            label: `${formatCount(side)} m`, selected: side === settings.side, href: hrefWith({ side }),
          }))} />
        )}
        {settings.layer === "clusters" && (
          <Choice label="Méthode" options={METHODS.map(({ value, label }) => ({
            label, selected: value === settings.method, href: hrefWith({ method: value }),
          }))} />
        )}
        <Choice label="Affichage" options={LAYERS.map(({ value, label }) => ({
          label, selected: value === settings.layer, href: hrefWith({ layer: value }),
        }))} />
      </div>
    </div>
  );
}

type ChoiceProps = { label: string; options: { label: string; href: string; selected: boolean }[] };

function Choice({ label, options }: ChoiceProps) {
  return (
    <nav aria-label={label} className="flex max-w-full overflow-x-auto rounded-md border border-input text-sm">
      {options.map((option) => (
        <Link key={option.label} href={option.href} scroll={false}
          aria-current={option.selected ? "true" : undefined}
          className="px-2.5 py-1.5 whitespace-nowrap sm:px-3 text-muted-foreground not-first:border-l hover:text-foreground aria-[current]:bg-primary aria-[current]:text-primary-foreground">
          {option.label}
        </Link>
      ))}
    </nav>
  );
}
