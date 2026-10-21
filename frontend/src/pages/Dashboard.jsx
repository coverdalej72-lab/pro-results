import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Plus, Warehouse } from "lucide-react";
import { api, fmt, fmtInt } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { PageHeader, StatCard, Empty } from "../components/StatCard";
import { BatchCard } from "../components/BatchCard";
import { BatchDialog } from "../components/BatchDialog";
import { OverlayCharts } from "../components/OverlayCharts";
import { Button } from "../components/ui/button";

export default function Dashboard() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [farms, setFarms] = useState(null);
  const [batches, setBatches] = useState([]);
  const [open, setOpen] = useState(false);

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
  const last = closed[0];
  const totalBirds = active.reduce((a, b) => a + b.totals.placed - b.totals.morts - b.totals.caught, 0);

  return (
    <div>
      <PageHeader eyebrow={`G'day ${user?.name || ""}`.trim()} title="Your farm results">
        {farms.length > 0 && (
          <Button onClick={() => setOpen(true)} className="rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E]" data-testid="dashboard-new-batch-btn">
            <Plus size={16} /> New batch
          </Button>
        )}
      </PageHeader>

      {farms.length === 0 ? (
        <Empty testId="dashboard-empty" title="Set up your first farm" text="Add your farm and as many sheds as you have. Then place a batch and paste catches straight from the weighbridge email.">
          <Button onClick={() => nav("/farms")} className="rounded-full bg-[#0F2942]" data-testid="dashboard-add-farm-btn"><Warehouse size={16} /> Add a farm</Button>
        </Empty>
      ) : (
        <>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-10">
            <StatCard tone="navy" label="Farms" value={farms.length} sub={`${farms.reduce((a, f) => a + f.sheds.length, 0)} sheds`} testId="stat-farms" />
            <StatCard label="Active batches" value={active.length} sub={`${fmtInt(totalBirds)} birds on hand`} testId="stat-active" delay={60} />
            <StatCard tone="gold" label="Last batch CFCR" value={fmt(last?.totals.cfcr, 3)} sub={last ? last.name : "No closed batch yet"} testId="stat-last-cfcr" delay={120} />
            <StatCard label="Last batch FCR" value={fmt(last?.totals.fcr, 3)} sub={last ? `cAge ${fmt(last.totals.cage, 1)}` : "—"} testId="stat-last-fcr" delay={180} />
          </div>

          <h2 className="font-display text-2xl font-bold text-[#0F2942] mb-4">Active batches</h2>
          {active.length === 0 ? (
            <Empty testId="dashboard-no-active" title="No active batches" text="Start a new placement to begin tracking.">
              <Button onClick={() => setOpen(true)} className="rounded-full bg-[#0F2942]" data-testid="dashboard-empty-new-batch-btn"><Plus size={16} /> New batch</Button>
            </Empty>
          ) : (
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">{active.map((b, i) => <BatchCard key={b.id} b={b} i={i} />)}</div>
          )}

          {batches.length > 0 && (
            <>
              <h2 className="font-display text-2xl font-bold text-[#0F2942] mt-12 mb-1">Results analytics</h2>
              <p className="text-sm text-slate-500 mb-4">{active[0] ? `${active[0].name} (gold line) compared with every batch on ${active[0].farm_name} in the last 12 months` : "All batches in the last 12 months"}</p>
              <OverlayCharts batchId={active[0]?.id} />
            </>
          )}

          {closed.length > 0 && (
            <>
              <h2 className="font-display text-2xl font-bold text-[#0F2942] mt-12 mb-4">Recent results</h2>
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">{closed.slice(0, 3).map((b, i) => <BatchCard key={b.id} b={b} i={i} />)}</div>
            </>
          )}
        </>
      )}
      <BatchDialog open={open} onOpenChange={setOpen} farms={farms} onSaved={(b) => nav(`/batches/${b.id}`)} />
    </div>
  );
}
