import { Leaf, BarChart3, Table2, Navigation } from "lucide-react";

const features = [
  { icon: Leaf, text: "Palette de couleurs cohérente (olive)" },
  { icon: BarChart3, text: "Hiérarchie claire via cartes, tableaux et graphiques" },
  { icon: Table2, text: "Contraste lisible et typographie simple" },
  { icon: Navigation, text: "Navigation simple via une barre latérale persistante" },
];

export default function About() {
  return (
    <div className="p-6 lg:p-8 max-w-2xl">
      <h1 className="text-2xl lg:text-3xl  font-bold text-foreground mb-6">
        À propos
      </h1>

      <div className="bg-olive-paler/50 rounded-lg p-6 border border-olive-light/20 opacity-0 animate-fade-in">
        <h2 className="text-xl  font-semibold text-foreground mb-4">
          Tableau de bord logistique des olives
        </h2>
        
        <p className="text-muted-foreground mb-6">
          Application de démonstration pour visualiser les flux de lots, le stock et la liste d'attente.
        </p>

        <h3 className="text-lg font-semibold text-foreground mb-4">
          Principes de conception
        </h3>

        <ul className="space-y-3">
          {features.map((feature, idx) => (
            <li 
              key={idx} 
              className="flex items-center gap-3 text-muted-foreground opacity-0 animate-fade-in"
              style={{ animationDelay: `${(idx + 1) * 100}ms` }}
            >
              <feature.icon className="w-5 h-5 text-olive-primary flex-shrink-0" />
              <span>{feature.text}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
