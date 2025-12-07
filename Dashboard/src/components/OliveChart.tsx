import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { FlowData } from '@/lib/data';

interface OliveChartProps {
  data: FlowData[];
}

export function OliveChart({ data }: OliveChartProps) {
  return (
    <div className="bg-olive-paler/50 backdrop-blur-sm rounded-lg p-4 border border-olive-light/20 opacity-0 animate-fade-in" style={{ animationDelay: '200ms' }}>
      <h3 className="text-base  font-semibold text-foreground mb-4">
        Flux de lots d'olives (7 derniers jours)
      </h3>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={data} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--olive-light) / 0.4)" />
          <XAxis 
            dataKey="date" 
            tick={{ fill: 'hsl(var(--muted-foreground))', fontSize: 11 }}
            axisLine={{ stroke: 'hsl(var(--olive-primary))' }}
          />
          <YAxis 
            tick={{ fill: 'hsl(var(--muted-foreground))', fontSize: 11 }}
            axisLine={{ stroke: 'hsl(var(--olive-primary))' }}
            label={{ value: 'Lots (kg)', angle: -90, position: 'insideLeft', fill: 'hsl(var(--muted-foreground))', fontSize: 11 }}
          />
          <Tooltip 
            contentStyle={{ 
              backgroundColor: 'hsl(var(--olive-pale))', 
              border: '1px solid hsl(var(--olive-primary))',
              borderRadius: '8px',
              fontSize: '12px'
            }}
          />
          <Legend 
            wrapperStyle={{ fontSize: '12px' }}
          />
          <Line 
            type="monotone" 
            dataKey="arrivals" 
            name="Arrivées"
            stroke="hsl(var(--olive-primary))" 
            strokeWidth={2}
            dot={{ fill: 'hsl(var(--olive-primary))', strokeWidth: 2 }}
            activeDot={{ r: 6, fill: 'hsl(var(--olive-dark))' }}
          />
          <Line 
            type="monotone" 
            dataKey="departures" 
            name="Départs"
            stroke="hsl(var(--olive-accent))" 
            strokeWidth={2}
            strokeDasharray="5 5"
            dot={{ fill: 'hsl(var(--olive-accent))', strokeWidth: 2 }}
            activeDot={{ r: 6, fill: 'hsl(var(--accent))' }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
