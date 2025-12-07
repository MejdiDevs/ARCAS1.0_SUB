import { useMemo } from "react";
import { DataTable } from "@/components/DataTable";
import { generateWaitlistRows, WaitlistRow } from "@/lib/data";

const columns = [
  { key: 'id' as const, header: 'ID attente' },
  { key: 'farm' as const, header: 'Ferme (arabe)' },
  { key: 'quantity' as const, header: 'Quantité (kg)', align: 'right' as const },
  { key: 'reason' as const, header: 'Motif' },
  { key: 'created' as const, header: 'Créé le' },
];

export default function Waitlist() {
  const data = useMemo(() => generateWaitlistRows(8), []);

  return (
    <div className="p-6 lg:p-8">
      <h1 className="text-2xl lg:text-3xl  font-bold text-foreground mb-6">
        Liste d'attente
      </h1>
      <p className="text-muted-foreground mb-6">
        Lots qui n'ont pas pu être traités immédiatement (capacité, transport, etc.).
      </p>

      <DataTable<WaitlistRow> columns={columns} data={data} />
    </div>
  );
}
