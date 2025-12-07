import { useMemo } from "react";
import { DataTable } from "@/components/DataTable";
import { generateInventoryRows, InventoryRow } from "@/lib/data";

const columns = [
  { key: 'id' as const, header: 'Lot' },
  { key: 'variety' as const, header: 'Variété' },
  { key: 'quantity' as const, header: 'Quantité (kg)', align: 'right' as const },
  { key: 'location' as const, header: 'Emplacement' },
  { key: 'note' as const, header: 'Remarques' },
];

export default function Stock() {
  const data = useMemo(() => generateInventoryRows(12), []);

  return (
    <div className="p-6 lg:p-8">
      <h1 className="text-2xl lg:text-3xl  font-bold text-foreground mb-6">
        Stock actuel
      </h1>

      <DataTable<InventoryRow> columns={columns} data={data} />
    </div>
  );
}
