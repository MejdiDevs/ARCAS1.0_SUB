import { LayoutDashboard, Package, Clock, Info } from "lucide-react";
import { NavLink } from "@/components/NavLink";
import { cn } from "@/lib/utils";

const navItems = [
  { title: "Tableau de bord", path: "/", icon: LayoutDashboard },
  { title: "Stock", path: "/stock", icon: Package },
  { title: "Liste d'attente", path: "/waitlist", icon: Clock },
  { title: "À propos", path: "/about", icon: Info },
];

export function AppSidebar() {
  return (
    <aside className="w-64 min-h-screen bg-sidebar flex flex-col">
      {/* Logo */}
      <div className="px-6 py-6">
        <h1 className="text-2xl  font-bold text-sidebar-foreground tracking-wide">
          OLIVA
        </h1>
        <p className="text-sm text-sidebar-foreground/70 mt-1">
          Tableau de bord logistique
        </p>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4">
        <ul className="space-y-1">
          {navItems.map((item, idx) => (
            <li key={item.path} className="opacity-0 animate-slide-in-left" style={{ animationDelay: `${idx * 50}ms` }}>
              <NavLink
                to={item.path}
                end={item.path === "/"}
                className={cn(
                  "flex items-center gap-3 px-4 py-3 rounded-lg text-sidebar-foreground/80",
                  "hover:bg-sidebar-accent hover:text-sidebar-foreground transition-all duration-200"
                )}
                activeClassName="bg-sidebar-primary text-sidebar-primary-foreground font-medium"
              >
                <item.icon className="w-5 h-5" />
                <span>{item.title}</span>
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>

      {/* Footer */}
      <div className="px-6 py-4 border-t border-sidebar-border">
        <p className="text-xs text-sidebar-foreground/50">
          © Olive Logistics
        </p>
      </div>
    </aside>
  );
}
