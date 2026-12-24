"use client";

import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { Suspense } from "react";

const PAGES = [
  { path: "/", label: "Tableau de bord" },
  { path: "/carte", label: "Carte" },
  { path: "/temps", label: "Rythmes" },
];
const SHARED_FILTERS = ["start", "end", "category", "department"];

export function SiteHeader() {
  return (
    <header className="flex min-h-16 flex-wrap items-center gap-x-8 gap-y-1 py-3">
      <p className="font-semibold">Crime Intelligence</p>
      <Suspense fallback={<Navigation query="" />}>
        <FilteredNavigation />
      </Suspense>
    </header>
  );
}

/** Les filtres suivent l'utilisateur d'une page à l'autre. */
function FilteredNavigation() {
  const current = useSearchParams();
  const kept = SHARED_FILTERS.flatMap((name) => {
    const value = current.get(name);
    return value ? [[name, value]] : [];
  });
  const query = new URLSearchParams(kept).toString();
  return <Navigation query={query && `?${query}`} />;
}

function Navigation({ query }: { query: string }) {
  const pathname = usePathname();
  return (
    <nav aria-label="Pages" className="flex gap-5 text-sm">
      {PAGES.map(({ path, label }) => (
        <Link key={path} href={path + query} aria-current={pathname === path ? "page" : undefined}
          className="border-b-2 border-transparent py-1 text-muted-foreground hover:text-foreground aria-[current]:border-foreground aria-[current]:font-medium aria-[current]:text-foreground">
          {label}
        </Link>
      ))}
    </nav>
  );
}
