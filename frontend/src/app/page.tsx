import { Suspense } from "react";

import { Dashboard } from "@/features/dashboard/dashboard";
import { Loading } from "@/features/filters/filtered-page";

export default function Page({ searchParams }: PageProps<"/">) {
  return (
    <Suspense fallback={<Loading />}>
      <Dashboard searchParams={searchParams} />
    </Suspense>
  );
}
