import { useMemo } from "react";
import { MetricCard } from "@/components/MetricCard";
import { OliveChart } from "@/components/OliveChart";
import { generateFlowData, generateWaitlistRows } from "@/lib/data";

export default function Dashboard() {
  const flowData = useMemo(() => generateFlowData(7), []);
  const waitlistCount = useMemo(() => generateWaitlistRows().length, []);

  const totalArrivals = flowData.reduce((sum, d) => sum + d.arrivals, 0);
  const totalDepartures = flowData.reduce((sum, d) => sum + d.departures, 0);
  const netChange = totalArrivals - totalDepartures;

  // ---- Placeholder sensor values ----
  const temperature = "22°C";
  const humidity = "48%";
  const fuelLevel = "67%";
  const co2 = "320 ppm";

  return (
    <div className="p-6 lg:p-8">
      <h1 className="text-2xl lg:text-3xl  font-bold text-foreground mb-6">
        Vue d'ensemble logistique des olives
      </h1>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Metrics Grid (1/3 width) */}
        <div className="lg:col-span-1 grid grid-cols-1 sm:grid-cols-2 gap-4">
          <MetricCard
            title="Arrivées totales"
            value={`${totalArrivals} kg`}
            subtitle="7 derniers jours"
            delay={0}
          />
          <MetricCard
            title="Départs totaux"
            value={`${totalDepartures} kg`}
            subtitle="7 derniers jours"
            delay={50}
          />
          <MetricCard
            title="Variation nette du stock"
            value={`${netChange >= 0 ? '+' : ''}${netChange} kg`}
            subtitle="Arrivées – Départs"
            delay={100}
          />
          <MetricCard
            title="Lots en liste d'attente"
            value={String(waitlistCount)}
            subtitle="En attente de capacité / transport"
            delay={150}
          />

          {/* ---- NEW Sensor Data Cards ---- */}
          <MetricCard
            title="Température"
            value={temperature}
            subtitle="Capteurs internes"
            delay={200}
          />
          <MetricCard
            title="Humidité"
            value={humidity}
            subtitle="Capteurs internes"
            delay={250}
          />
          <MetricCard
            title="Niveau de carburant"
            value={fuelLevel}
            subtitle="Générateur / Transport"
            delay={300}
          />
          <MetricCard
            title="Émissions CO₂"
            value={co2}
            subtitle="Capteurs environnement"
            delay={350}
          />
        </div>

        {/* Chart (2/3 width) */}
        <div className="lg:col-span-2">
          <OliveChart data={flowData} />
        </div>
      </div>
    </div>
  );
}