import { Section } from "@/components/section";
import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table";
import type { TimeSlot } from "@/lib/api";
import { formatChange, formatCount, formatDecimal } from "@/lib/format";

import { DeviationChart } from "./deviation-chart";
import { listDistinct, slotName, type SlotKind } from "./labels";

type Props = { kind: SlotKind; title: string; note: string; slots: TimeSlot[] };

export function ProfileSection({ kind, title, note, slots }: Props) {
  const masked = slots.filter(({ incidents }) => incidents === null).length;
  const comparable = slots.some(({ deviation }) => deviation !== null);

  return (
    <Section title={title} note={note}>
      {comparable ? (
        <>
          <Findings kind={kind} slots={slots} />
          <DeviationChart kind={kind} slots={slots} />
        </>
      ) : (
        <p className="text-sm">Pas assez d&apos;incidents ou de jours pour comparer.</p>
      )}
      {masked > 0 && (
        <p className="mt-3 text-sm">
          Créneaux de 1 à 4 incidents, masqués : {masked}.
        </p>
      )}
      <details className="mt-3 text-sm">
        <summary className="w-fit cursor-pointer text-muted-foreground hover:text-foreground">
          Voir les chiffres
        </summary>
        <Table className="mt-2 max-w-2xl">
          <TableHeader>
            <TableRow>
              <TableHead className="pl-0">Créneau</TableHead>
              <TableHead className="text-right">Incidents</TableHead>
              <TableHead className="text-right">Par jour</TableHead>
              <TableHead className="text-right">Écart</TableHead>
              <TableHead className="pr-0 text-right">Marge</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody className="tabular-nums">
            {slots.map(({ key, incidents, per_day, deviation }) => (
              <TableRow key={key}>
                <TableCell className="pl-0 first-letter:uppercase">{slotName(kind, key)}</TableCell>
                <TableCell className="text-right">{formatCount(incidents)}</TableCell>
                <TableCell className="text-right">{formatDecimal(per_day)}</TableCell>
                <TableCell className={deviation?.is_distinct ? "text-right font-medium" : "text-right text-muted-foreground"}>
                  {formatChange(deviation?.pct ?? null)}
                </TableCell>
                <TableCell className="pr-0 text-right text-muted-foreground">
                  {deviation ? `${formatChange(deviation.low_pct)} à ${formatChange(deviation.high_pct)}` : "–"}
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </details>
    </Section>
  );
}

function Findings({ kind, slots }: Pick<Props, "kind" | "slots">) {
  const above = listDistinct(kind, slots, "above");
  const below = listDistinct(kind, slots, "below");
  if (!above && !below) {
    return <p className="mb-3 text-sm">Aucun écart ne se distingue du hasard.</p>;
  }
  return (
    <dl className="mb-3 grid gap-1 text-sm">
      {above && <Finding label="Au-dessus de la moyenne" value={above} />}
      {below && <Finding label="En dessous" value={below} />}
    </dl>
  );
}

function Finding({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-wrap gap-x-1.5">
      <dt className="text-muted-foreground">{label} :</dt>
      <dd className="font-medium">{value}</dd>
    </div>
  );
}
