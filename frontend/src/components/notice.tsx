type Props = { title: string; children: React.ReactNode };

export function Notice({ title, children }: Props) {
  return (
    <section className="py-12">
      <h1 className="text-xl font-semibold">{title}</h1>
      <p className="mt-2 text-muted-foreground">{children}</p>
    </section>
  );
}
