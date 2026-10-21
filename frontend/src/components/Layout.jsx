import { NavLink, useNavigate } from "react-router-dom";
import { LayoutDashboard, Warehouse, Layers, LineChart, LogOut, Settings } from "lucide-react";
import { useAuth } from "../context/AuthContext";

const NAV = [
  { to: "/", label: "Home", icon: LayoutDashboard, id: "dashboard" },
  { to: "/farms", label: "Farms", icon: Warehouse, id: "farms" },
  { to: "/batches", label: "Batches", icon: Layers, id: "batches" },
  { to: "/analytics", label: "Analytics", icon: LineChart, id: "analytics" },
  { to: "/settings", label: "Settings", icon: Settings, id: "settings" },
];

const linkCls = ({ isActive }) =>
  `flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold transition-colors duration-200 ${
    isActive ? "bg-[#0F2942] text-white" : "text-slate-600 hover:bg-slate-100"
  }`;

export default function Layout({ children }) {
  const { user, logout, bgUrl } = useAuth();
  const nav = useNavigate();
  return (
    <div className="min-h-screen pb-24 md:pb-10 relative">
      <div aria-hidden className="fixed inset-0 -z-10 bg-cover bg-center" style={{ backgroundImage: `url(${bgUrl || "/my-farm.jpg"})` }} data-testid="app-background" />
      <div aria-hidden className="fixed inset-0 -z-10 bg-gradient-to-b from-slate-50/85 via-slate-50/90 to-slate-50/95" />
      <header className="sticky top-0 z-30 backdrop-blur-xl bg-white/80 border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <button onClick={() => nav("/")} className="flex items-center gap-2" data-testid="brand-home-link">
            <span className="w-9 h-9 rounded-lg bg-[#0F2942] grid place-items-center text-[#D4AF37] font-display font-extrabold text-lg">P</span>
            <span className="font-display font-extrabold text-xl tracking-tight text-[#0F2942]">
              Pro<span className="text-[#D4AF37]">Results</span>
            </span>
          </button>
          <nav className="hidden md:flex items-center gap-1">
            {NAV.map((n) => (
              <NavLink key={n.to} to={n.to} end={n.to === "/"} className={linkCls} data-testid={`nav-${n.id}`}>
                <n.icon size={16} /> {n.label}
              </NavLink>
            ))}
          </nav>
          <div className="flex items-center gap-3">
            <span className="hidden sm:block text-xs text-slate-500" data-testid="current-user-email">{user?.business_name || user?.email}</span>
            <button onClick={logout} className="p-2 rounded-full hover:bg-slate-100 text-slate-600" data-testid="logout-btn" title="Log out">
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </header>
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8">{children}</main>
      <nav className="md:hidden fixed bottom-0 inset-x-0 z-30 bg-white/90 backdrop-blur-xl border-t border-slate-200 grid grid-cols-5">
        {NAV.map((n) => (
          <NavLink
            key={n.to}
            to={n.to}
            end={n.to === "/"}
            data-testid={`mobile-nav-${n.id}`}
            className={({ isActive }) =>
              `flex flex-col items-center gap-1 py-3 text-[11px] font-semibold ${isActive ? "text-[#0F2942]" : "text-slate-400"}`
            }
          >
            <n.icon size={20} /> {n.label}
          </NavLink>
        ))}
      </nav>
    </div>
  );
}
