import type { Metadata } from "next";
import { Suspense } from "react";

import { Loading } from "@/features/filters/filtered-page";
import { TemporalPage } from "@/features/temporal/temporal-page";

export const metadata: Metadata = { title: "Rythmes · Crime Intelligence" };

export default function Page({ searchParams }: PageProps<"/temps">) {
  return (
    <Suspense fallback={<Loading />}>
      <TemporalPage searchParams={searchParams} />
    </Suspense>
  );
}
