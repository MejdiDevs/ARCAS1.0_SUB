// Sample data generation functions for the olive logistics dashboard

export interface FlowData {
  date: string;
  arrivals: number;
  departures: number;
}

export interface InventoryRow {
  id: string;
  variety: string;
  quantity: number;
  location: string;
  note: string;
}

export interface WaitlistRow {
  id: string;
  farm: string;
  quantity: number;
  reason: string;
  created: string;
}

export function generateFlowData(days: number = 7): FlowData[] {
  const today = new Date();
  const data: FlowData[] = [];
  const baseArrival = 80;
  const baseDeparture = 70;

  for (let i = 0; i < days; i++) {
    const d = new Date(today);
    d.setDate(d.getDate() - (days - 1 - i));
    
    data.push({
      date: d.toLocaleDateString('fr-FR', { day: '2-digit', month: 'short' }),
      arrivals: Math.max(baseArrival + Math.floor(Math.random() * 41) - 20, 0),
      departures: Math.max(baseDeparture + Math.floor(Math.random() * 31) - 15, 0),
    });
  }

  return data;
}

export function generateInventoryRows(n: number = 12): InventoryRow[] {
  const varieties = ["Chetoui", "Chemlali", "Koroneiki", "Arbequina"];
  const locations = ["Cuve A", "Cuve B", "Cuve C", "Cave 1", "Cave 2"];
  const notes = ["Vrac", "Filtré", "Bio"];
  const rows: InventoryRow[] = [];

  for (let i = 1; i <= n; i++) {
    rows.push({
      id: `LOT-${1000 + i}`,
      variety: varieties[Math.floor(Math.random() * varieties.length)],
      quantity: Math.floor(Math.random() * 1901) + 600,
      location: locations[Math.floor(Math.random() * locations.length)],
      note: notes[Math.floor(Math.random() * notes.length)],
    });
  }

  return rows;
}

export function generateWaitlistRows(n: number = 8): WaitlistRow[] {
  const reasons = [
    "Capacité de stockage pleine",
    "Aucun camion disponible",
    "Contrôle qualité",
    "Priorité en attente",
  ];
  const farms = [
    "مزرعة محسن",
    "مزرعة علي",
    "مزرعة محمد",
    "مزرعة باسم",
    "مزرعة مجدي",
    "مزرعة عمر",
    "مزرعة دومينوز",
  ];
  const rows: WaitlistRow[] = [];
  const now = new Date();

  for (let i = 1; i <= n; i++) {
    const created = new Date(now);
    created.setHours(created.getHours() - Math.floor(Math.random() * 40) - 1);
    
    rows.push({
      id: `W-${200 + i}`,
      farm: farms[Math.floor(Math.random() * farms.length)],
      quantity: Math.floor(Math.random() * 801) + 400,
      reason: reasons[Math.floor(Math.random() * reasons.length)],
      created: created.toLocaleDateString('fr-FR', { 
        day: '2-digit', 
        month: 'short',
        hour: '2-digit',
        minute: '2-digit'
      }),
    });
  }

  return rows;
}
