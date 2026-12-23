import { toSearchParams, type Filters, type Metadata } from "@/lib/api";

export type SearchParams = Record<string, string | string[] | undefined>;

const DAY = /^\d{4}-\d{2}-\d{2}$/;

/** Une page filtrable : son adresse et ses réglages propres, conservés quand un filtre change. */
export type View = { path: string; settings?: Record<string, string> };

export function viewHref(view: View, filters: Filters): string {
  const query = toSearchParams(filters);
  for (const [name, value] of Object.entries(view.settings ?? {})) query.set(name, value);
  return `${view.path}?${query}`;
}

/** Lien qui applique le filtre, ou le retire s'il est déjà actif. */
export function toggleHref(
  view: View, filters: Filters, name: "category" | "department", code: string,
): string {
  return viewHref(view, { ...filters, [name]: filters[name] === code ? undefined : code });
}

/** Lit les filtres dans l'URL ; par défaut, la dernière année présente dans les données. */
export function readFilters(params: SearchParams, lastDay: string): Filters {
  const read = (name: string) => {
    const value = params[name];
    return typeof value === "string" && value !== "" ? value : undefined;
  };
  const readDay = (name: string, fallback: string) => {
    const value = read(name);
    return value && DAY.test(value) ? value : fallback;
  };
  const year = lastDay.slice(0, 4);
  return {
    start: readDay("start", `${year}-01-01`),
    end: readDay("end", lastDay),
    category: read("category"),
    department: read("department"),
  };
}

/** Une entrée par année couverte, de la plus récente à la plus ancienne. */
export function yearPeriods(firstDay: string, lastDay: string) {
  const first = Number(firstDay.slice(0, 4));
  const last = Number(lastDay.slice(0, 4));
  return Array.from({ length: last - first + 1 }, (_, index) => {
    const year = String(last - index);
    return {
      label: year,
      start: firstDay > `${year}-01-01` ? firstDay : `${year}-01-01`,
      end: lastDay < `${year}-12-31` ? lastDay : `${year}-12-31`,
    };
  });
}

export function findLabel(options: Metadata["categories"], code?: string) {
  return options.find((option) => option.code === code)?.label;
}
