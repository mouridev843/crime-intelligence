import type { Metadata } from "next";
import { Suspense } from "react";

import { Loading } from "@/features/filters/filtered-page";
import { MapPage } from "@/features/map/map-page";

export const metadata: Metadata = { title: "Carte · Crime Intelligence" };

export default function Page({ searchParams }: PageProps<"/carte">) {
  return (
    <Suspense fallback={<Loading />}>
      <MapPage searchParams={searchParams} />
    </Suspense>
  );
}
