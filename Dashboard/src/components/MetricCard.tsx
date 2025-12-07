import { cn } from "@/lib/utils";

interface MetricCardProps {
  title: string;
  value: string;
  subtitle?: string;
  className?: string;
  delay?: number;
}

export function MetricCard({ title, value, subtitle, className, delay = 0 }: MetricCardProps) {
  return (
    <div 
      className={cn(
        "bg-olive-light/30 backdrop-blur-sm rounded-lg p-5 border border-olive-light/20",
        "opacity-0 animate-fade-in hover:bg-olive-light/40 transition-colors duration-300",
        className
      )}
      style={{ animationDelay: `${delay}ms` }}
    >
      <h3 className="text-sm font-medium text-muted-foreground mb-1">{title}</h3>
      <p className="text-2xl  font-bold text-foreground">{value}</p>
      {subtitle && (
        <p className="text-xs text-muted-foreground mt-1">{subtitle}</p>
      )}
    </div>
  );
}
