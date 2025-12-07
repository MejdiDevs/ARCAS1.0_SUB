import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { ScrollArea } from "@/components/ui/scroll-area";
import { cn } from "@/lib/utils";

interface Column<T> {
  key: keyof T;
  header: string;
  align?: 'left' | 'right' | 'center';
}

interface DataTableProps<T extends object> {
  columns: Column<T>[];
  data: T[];
  className?: string;
}

export function DataTable<T extends object>({ columns, data, className }: DataTableProps<T>) {
  return (
    <div className={cn("rounded-lg border border-olive-light/30 overflow-hidden opacity-0 animate-fade-in", className)} style={{ animationDelay: '100ms' }}>
      <ScrollArea className="h-[400px]">
        <Table>
          <TableHeader className="sticky top-0 bg-olive-primary">
            <TableRow className="hover:bg-olive-primary">
              {columns.map((col) => (
                <TableHead 
                  key={String(col.key)} 
                  className={cn(
                    "text-primary-foreground font-semibold",
                    col.align === 'right' && "text-right",
                    col.align === 'center' && "text-center"
                  )}
                >
                  {col.header}
                </TableHead>
              ))}
            </TableRow>
          </TableHeader>
          <TableBody>
            {data.map((row, idx) => (
              <TableRow 
                key={idx} 
                className={cn(
                  "transition-colors",
                  idx % 2 === 0 ? "bg-background" : "bg-table-alt",
                  "hover:bg-olive-accent/20"
                )}
              >
                {columns.map((col) => (
                  <TableCell 
                    key={String(col.key)}
                    className={cn(
                      col.align === 'right' && "text-right",
                      col.align === 'center' && "text-center"
                    )}
                  >
                    {String(row[col.key])}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </ScrollArea>
    </div>
  );
}
