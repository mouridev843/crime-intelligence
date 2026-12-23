import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table";
import { Section } from "@/components/section";
import type { MonthCount } from "@/lib/api";
import { formatCount, formatDecimal, formatMonth } from "@/lib/format";

import { MonthlyChart } from "./monthly-chart";

export function MonthlySection({ months }: { months: MonthCount[] }) {
  const masked = months.filter((item) => item.incidents === null).length;

  return (
    <Section title="Évolution mensuelle" note="Moyenne d'incidents par jour : les mois courts ou incomplets restent comparables.">
      <MonthlyChart months={months} />
      {masked > 0 && (
        <p className="mt-3 text-sm">
          {masked === 1 ? "1 mois compte" : `${masked} mois comptent`} de 1 à 4 incidents : ces
          effectifs sont masqués et n&apos;apparaissent pas sur la courbe.
        </p>
      )}
      <details className="mt-3 text-sm">
        <summary className="w-fit cursor-pointer text-muted-foreground hover:text-foreground">
          Voir les chiffres
        </summary>
        <Table className="mt-2 max-w-2xl">
          <TableHeader>
            <TableRow>
              <TableHead>Mois</TableHead>
              <TableHead className="text-right">Incidents</TableHead>
              <TableHead className="text-right">Par jour</TableHead>
              <TableHead className="text-right">Un an plus tôt</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody className="tabular-nums">
            {months.map((item) => (
              <TableRow key={item.month}>
                <TableCell className="first-letter:uppercase">{formatMonth(item.month)}</TableCell>
                <TableCell className="text-right">{formatCount(item.incidents)}</TableCell>
                <TableCell className="text-right">{formatDecimal(item.per_day)}</TableCell>
                <TableCell className="text-right">{formatDecimal(item.previous_per_day)}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </details>
    </Section>
  );
}
