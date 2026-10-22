import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Plus, Warehouse } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { PageHeader, Empty } from "../components/StatCard";
import { BatchCard } from "../components/BatchCard";
import { BatchDialog } from "../components/BatchDialog";
import { BatchView } from "../components/BatchView";
import { OverlayCharts } from "../components/OverlayCharts";
import { Button } from "../components/ui/button";

export default function Dashboard() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [farms, setFarms] = useState(null);
  const [batches, setBatches] = useState([]);
  const [open, setOpen] = useState(false);
  const [sel, setSel] = useState(null);

  const load = () => {
    api.get("/farms").then((r) => setFarms(r.data));
    api.get("/batches").then((r) => setBatches(r.data));
  };
  useEffect(() => {
    load();
  }, []);

  if (farms === null) return <div className="text-slate-500">Loading…</div>;
  const active = batches.filter((b) => b.status === "active");
  const closed = batches.filter((b) => b.status !== "active");
  const current = active.find((b) => b.id === sel) || active[0];

  const newBtn = (id) => (
    <Button onClick={() => setOpen(true)} className="rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E]" data-testid={id}>
      <Plus size={16} /> New batch
    </Button>
  );

  if (farms.length === 0)
    return (
      <div>
        <PageHeader eyebrow={`G'day ${user?.name || ""}`.trim()} title="Your farm results" />
        <Empty testId="dashboard-empty" title="Set up your first farm" text="Add your farm and as many sheds as you have. Then place a batch and paste catches straight from the weighbridge email.">
          <Button onClick={() => nav("/settings")} className="rounded-full bg-[#0F2942]" data-testid="dashboard-add-farm-btn"><Warehouse size={16} /> Add a farm</Button>
        </Empty>
      </div>
    );

  return (
    <div>
      {active.length > 1 && (
        <div className="flex flex-wrap items-center gap-2 mb-6" data-testid="home-batch-switcher">
          <span className="text-xs font-bold uppercase tracking-wider text-slate-400 mr-1">Current batches</span>
          {active.map((b) => (
            <button key={b.id} onClick={() => setSel(b.id)} data-testid={`home-batch-pill-${b.id}`}
              className={`px-4 py-2 rounded-full text-sm font-semibold border transition-colors ${b.id === current?.id ? "bg-[#0F2942] text-white border-[#0F2942]" : "bg-white hover:bg-slate-50"}`}>
              {b.farm_name} · {b.name}
            </button>
          ))}
          <div className="ml-auto">{newBtn("dashboard-new-batch-btn")}</div>
        </div>
      )}

      {active.length === 1 && (
        <div className="flex justify-end mb-2">
          <button onClick={() => setOpen(true)} className="text-sm font-semibold text-[#0F2942] hover:text-[#D4AF37] flex items-center gap-1" data-testid="home-new-batch-link"><Plus size={14} /> New batch</button>
        </div>
      )}

      {current ? (
        <BatchView key={current.id} id={current.id} embedded eyebrowPrefix="Current batch · " />
      ) : (
        <>
          <PageHeader eyebrow={`G'day ${user?.name || ""}`.trim()} title="Your farm results">{newBtn("dashboard-new-batch-btn")}</PageHeader>
          <Empty testId="dashboard-no-active" title="No batch running" text="Start a new placement and it will stay open here on Home until you mark it finished.">
            {newBtn("dashboard-empty-new-batch-btn")}
          </Empty>
          {batches.length > 0 && (
            <div className="mt-10">
              <h2 className="font-display text-2xl font-bold text-[#0F2942] mb-4">Last 12 months</h2>
              <OverlayCharts />
            </div>
          )}
        </>
      )}

      {closed.length > 0 && (
        <>
          <div className="flex items-end justify-between mt-12 mb-4">
            <h2 className="font-display text-2xl font-bold text-[#0F2942]">Finished batches</h2>
            <button onClick={() => nav("/batches")} className="text-sm font-semibold text-[#0F2942] hover:text-[#D4AF37]" data-testid="home-view-all-batches">View all</button>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">{closed.slice(0, 3).map((b, i) => <BatchCard key={b.id} b={b} i={i} />)}</div>
        </>
      )}
      <BatchDialog open={open} onOpenChange={setOpen} farms={farms} onSaved={(b) => { setSel(b.id); load(); }} />
    </div>
  );
}
