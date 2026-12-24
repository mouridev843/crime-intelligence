import type { components } from "./api-types";

type Schemas = components["schemas"];
export type Metadata = Schemas["Metadata"];
export type Summary = Schemas["Summary"];
export type CategoryCount = Schemas["CategoryCount"];
export type MonthCount = Schemas["MonthCount"];
export type TemporalAnalysis = Schemas["TemporalAnalysis"];
export type TimeSlot = Schemas["TimeSlot"];
export type Areas = Schemas["Areas"];
export type DepartmentContour = Schemas["DepartmentContour"];
export type HexagonGrid = Schemas["HexagonGrid"];
export type ClusterAnalysis = Schemas["ClusterAnalysis"];

export type Filters = {
  start: string;
  end: string;
  category?: string;
  department?: string;
};

const API_URL = process.env.API_URL ?? "http://localhost:8000";

class InvalidFiltersError extends Error {}

async function get<T>(path: string, filters?: Filters, extra = ""): Promise<T> {
  const query = filters ? `?${toSearchParams(filters)}${extra}` : "";
  const response = await fetch(`${API_URL}/api/${path}${query}`);
  if (response.status === 422) throw new InvalidFiltersError(path);
  if (!response.ok) throw new Error(`API : ${response.status} sur ${path}`);
  return response.json();
}

export function toSearchParams(filters: Filters): URLSearchParams {
  const entries = Object.entries(filters).filter(([, value]) => value);
  return new URLSearchParams(entries as [string, string][]);
}

export const getMetadata = () => get<Metadata>("metadata");
export const getSummary = (filters: Filters) => get<Summary>("statistics/summary", filters);
export const getCategories = (filters: Filters) =>
  get<CategoryCount[]>("statistics/categories", filters);
export const getMonthly = (filters: Filters) => get<MonthCount[]>("statistics/monthly", filters);
export const getTemporal = (filters: Filters) =>
  get<TemporalAnalysis>("statistics/temporal", filters);
export const getAreas = (filters: Filters) => get<Areas>("statistics/areas", filters);
export const getContours = () => get<DepartmentContour[]>("map/departments");
export const getHexagons = (filters: Filters, side: number) =>
  get<HexagonGrid>("map/hexagons", filters, `&side_m=${side}`);
export const getClusters = (filters: Filters, method: ClusterAnalysis["method"]) =>
  get<ClusterAnalysis>("map/clusters", filters, `&method=${method}`);

/** Laisse l'API juger les filtres : ses règles ne sont pas recopiées ici. */
export async function checkFilters(filters: Filters): Promise<boolean> {
  try {
    await getSummary(filters);
    return true;
  } catch (error) {
    if (error instanceof InvalidFiltersError) return false;
    throw error;
  }
}
