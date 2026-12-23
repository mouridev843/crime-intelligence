import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";

import { Notice } from "@/components/notice";
import { checkFilters, getMetadata, type Filters, type Metadata } from "@/lib/api";

import { FilterBar } from "./filter-bar";
import { readFilters, type SearchParams, type View } from "./filters";

type Props = {
  view: View;
  searchParams: Promise<SearchParams>;
  children: (filters: Filters, metadata: Metadata) => React.ReactNode;
};

/** Cadre commun aux pages filtrables : avertissement, filtres et cas sans résultat. */
export async function FilteredPage({ view, searchParams, children }: Props) {
  await connection();
  const metadata = await getMetadata();
  const { first_day: firstDay, last_day: lastDay } = metadata;
  if (!firstDay || !lastDay) {
    return <Notice title="Aucun incident enregistré">Importez un fichier CSV pour alimenter l&apos;application.</Notice>;
  }
  const filters = readFilters(await searchParams, lastDay);
  const valid = await checkFilters(filters);

  return (
    <>
      {metadata.is_synthetic && (
        <p className="text-sm">
          <strong className="font-semibold">Données synthétiques.</strong>{" "}
          <span className="text-muted-foreground">
            Les incidents affichés sont inventés et ne décrivent aucune réalité locale.
          </span>
        </p>
      )}
      <FilterBar view={view} filters={filters} metadata={metadata} firstDay={firstDay} lastDay={lastDay} />
      {valid ? (
        <Suspense fallback={<Loading />}>{children(filters, metadata)}</Suspense>
      ) : (
        <Notice title="Filtres non valides">
          Vérifiez que la date de début précède la date de fin, ou{" "}
          <Link href={view.path} className="underline underline-offset-4">revenez à la vue par défaut</Link>.
        </Notice>
      )}
    </>
  );
}

export function Loading() {
  return <p role="status" className="py-24 text-muted-foreground">Chargement…</p>;
}
