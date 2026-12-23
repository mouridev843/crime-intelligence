type Props = { title: string; note: string; children: React.ReactNode };

export function Section({ title, note, children }: Props) {
  return (
    <section className="min-w-0">
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="mt-0.5 mb-4 max-w-prose text-sm text-muted-foreground">{note}</p>
      {children}
    </section>
  );
}
