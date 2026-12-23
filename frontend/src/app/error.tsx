"use client";

import { Button } from "@/components/ui/button";

export default function ErrorPage() {
  return (
    <section className="py-24">
      <h1 className="text-xl font-semibold">Les statistiques sont indisponibles</h1>
      <p className="mt-2 mb-6 text-muted-foreground">
        L&apos;API ne répond pas. Vérifiez qu&apos;elle est démarrée, puis réessayez.
      </p>
      <Button onClick={() => window.location.reload()}>Réessayer</Button>
    </section>
  );
}
