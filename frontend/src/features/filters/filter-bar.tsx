import Form from "next/form";
import Link from "next/link";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select";
import { type Filters, type Metadata } from "@/lib/api";

import { viewHref, yearPeriods, type View } from "./filters";

type Props = {
  view: View;
  filters: Filters;
  metadata: Metadata;
  firstDay: string;
  lastDay: string;
};

/** Formulaire GET : les filtres vivent dans l'URL, donc la vue se partage par un lien. */
export function FilterBar({ view, filters, metadata, firstDay, lastDay }: Props) {
  // Next.js garde les pages quittées dans le document : un identifiant fixe y serait en double.
  const id = `filters${view.path}`;
  return (
    <div className="border-y py-4">
      {/* La clé réinitialise les champs quand l'URL change par un autre moyen. */}
      <Form
        action={view.path}
        key={viewHref(view, filters)}
        className="grid grid-cols-2 items-end gap-x-3 gap-y-4 lg:flex"
      >
        {Object.entries(view.settings ?? {}).map(([name, value]) => (
          <input key={name} type="hidden" name={name} value={value} />
        ))}
        <Field id={`${id}-start`} label="Du">
          <Input id={`${id}-start`} name="start" type="date" required className="bg-background"
            defaultValue={filters.start} min={firstDay} max={lastDay} />
        </Field>
        <Field id={`${id}-end`} label="Au">
          <Input id={`${id}-end`} name="end" type="date" required className="bg-background"
            defaultValue={filters.end} min={firstDay} max={lastDay} />
        </Field>
        <Field id={`${id}-category`} label="Catégorie">
          <NativeSelect id={`${id}-category`} name="category" className="w-full"
            defaultValue={filters.category ?? ""}>
            <NativeSelectOption value="">Toutes</NativeSelectOption>
            {metadata.categories.map(({ code, label }) => (
              <NativeSelectOption key={code} value={code}>{label}</NativeSelectOption>
            ))}
          </NativeSelect>
        </Field>
        <Field id={`${id}-department`} label="Département">
          <NativeSelect id={`${id}-department`} name="department" className="w-full"
            defaultValue={filters.department ?? ""}>
            <NativeSelectOption value="">Tous</NativeSelectOption>
            {metadata.departments.map(({ code, label }) => (
              <NativeSelectOption key={code} value={code}>{label}</NativeSelectOption>
            ))}
          </NativeSelect>
        </Field>
        <Button type="submit" className="col-span-2 lg:col-span-1">Appliquer</Button>

        <nav aria-label="Années" className="col-span-2 flex flex-wrap gap-x-4 text-sm lg:ml-auto lg:h-8 lg:items-center">
          {yearPeriods(firstDay, lastDay).map(({ label, start, end }) => {
            const selected = filters.start === start && filters.end === end;
            return (
              <Link key={label} href={viewHref(view, { ...filters, start, end })}
                aria-current={selected ? "true" : undefined}
                className="py-1 text-muted-foreground underline-offset-4 hover:underline aria-[current]:font-medium aria-[current]:text-foreground">
                {label}
              </Link>
            );
          })}
          {(filters.category || filters.department) && (
            <Link href={viewHref(view, { start: filters.start, end: filters.end })}
              className="py-1 text-muted-foreground underline-offset-4 hover:underline">
              Tout afficher
            </Link>
          )}
        </nav>
      </Form>
    </div>
  );
}

function Field({ id, label, children }: { id: string; label: string; children: React.ReactNode }) {
  return (
    <div className="grid min-w-0 gap-1.5 lg:w-40">
      <Label htmlFor={id} className="text-xs text-muted-foreground">{label}</Label>
      {children}
    </div>
  );
}
