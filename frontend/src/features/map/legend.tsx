import type { ColorClass } from "@/lib/scale";

type Props = { classes: ColorClass[]; unit: string; hasMasked: boolean };

export function Legend({ classes, unit, hasMasked }: Props) {
  const format = (value: number) => value.toLocaleString("fr-FR");
  return (
    <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs">
      <p className="text-muted-foreground">Nombre d&apos;{unit}</p>
      <ul className="flex flex-wrap gap-x-4 gap-y-1">
        {classes.map(({ from, to, color }) => (
          <li key={from} className="flex items-center gap-1.5">
            <span aria-hidden className="size-3 rounded-xs border border-black/15" style={{ background: color }} />
            {to === null ? `${format(from)} et plus` : `${format(from)} à moins de ${format(to)}`}
          </li>
        ))}
        {hasMasked && (
          <li className="flex items-center gap-1.5">
            <span aria-hidden className="size-3 rounded-xs border border-black/40 bg-white" />
            Moins de 5 incidents, valeur masquée
          </li>
        )}
      </ul>
    </div>
  );
}
