import Link from "next/link";

import {
  Table, TableBody, TableCell, TableHead, TableHeader, TableRow,
} from "@/components/ui/table";
import { cn } from "@/lib/utils";

type Row = {
  code: string;
  label: string;
  href: string;
  value: number | null;
  display: string;
  details: string[];
};
type Props = { heading: string; valueHeading: string; detailHeadings: string[]; rows: Row[]; selected?: string };

/** Classement avec barres : chaque ligne est aussi un raccourci vers le filtre. */
export function RankingTable({ heading, valueHeading, detailHeadings, rows, selected }: Props) {
  const max = Math.max(1, ...rows.map((row) => row.value ?? 0));

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead className="pl-0">{heading}</TableHead>
          <TableHead className={cn("text-right", detailHeadings.length === 0 && "pr-0")}>{valueHeading}</TableHead>
          {detailHeadings.map((label) => (
            <TableHead key={label} className="text-right last:pr-0">{label}</TableHead>
          ))}
        </TableRow>
      </TableHeader>
      <TableBody className="tabular-nums">
        {rows.map((row) => (
          <TableRow key={row.code} aria-selected={selected === row.code}>
            <TableCell className="w-1/2 pl-0">
              <Link href={row.href} className={cn("underline-offset-4 hover:underline", selected === row.code && "font-semibold")}>
                {row.label}
              </Link>
              <div aria-hidden className={cn("mt-1.5 h-1.5 rounded-r-sm", selected && selected !== row.code ? "bg-chart-2" : "bg-chart-1")}
                style={{ width: `${(100 * (row.value ?? 0)) / max}%` }} />
            </TableCell>
            <TableCell className={cn("text-right font-medium", row.details.length === 0 && "pr-0")}>{row.display}</TableCell>
            {row.details.map((detail, index) => (
              <TableCell key={detailHeadings[index]} className="text-right text-muted-foreground last:pr-0">
                {detail}
              </TableCell>
            ))}
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
