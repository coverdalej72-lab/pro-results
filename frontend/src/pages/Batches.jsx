import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Plus } from "lucide-react";
import { api, fmt, fmtInt } from "../lib/api";
import { PageHeader, Empty } from "../components/StatCard";
import { BatchDialog } from "../components/BatchDialog";
import { HistoryImport } from "../components/HistoryImport";
import { Button } from "../components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";

export default function Batches() {
  const nav = useNavigate();
  const [farms, setFarms] = useState([]);
  const [batches, setBatches] = useState([]);
  const [farmId, setFarmId] = useState("all");
  const [open, setOpen] = useState(false);
  const [histOpen, setHistOpen] = useState(false);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    api.get("/farms").then((r) => setFarms(r.data));
  }, []);
  useEffect(() => {
    api.get("/batches", { params: farmId === "all" ? {} : { farm_id: farmId } }).then((r) => setBatches(r.data));
  }, [farmId, reload]);

  return (
    <div>
      <PageHeader eyebrow="History" title="Batches">
        <Select value={farmId} onValueChange={setFarmId}>
          <SelectTrigger className="w-44 h-11 rounded-full bg-white" data-testid="batches-farm-filter"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All farms</SelectItem>
            {farms.map((f) => <SelectItem key={f.id} value={f.id}>{f.name}</SelectItem>)}
          </SelectContent>
        </Select>
        <Button variant="outline" disabled={!farms.length} onClick={() => setHistOpen(true)} className="rounded-full h-11 border-[#0F2942]" data-testid="batches-add-history-btn">Add past result</Button>
        <Button disabled={!farms.length} onClick={() => setOpen(true)} className="rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E]" data-testid="batches-new-btn"><Plus size={16} /> New batch</Button>
      </PageHeader>
      {batches.length === 0 ? (
        <Empty testId="batches-empty" title="No batches yet" text={farms.length ? "Create a batch when you place chicks." : "Add a farm first, then create a batch."} />
      ) : (
        <div className="overflow-x-auto rounded-2xl border bg-white rise">
          <table className="w-full text-sm" data-testid="batches-table">
            <thead className="bg-[#0F2942] text-white text-[11px] uppercase tracking-wider">
              <tr>
                {["Batch", "Farm", "Placed", "Birds", "Caught", "Avg wt", "FCR", "CFCR", "cAge", "Liv %", "Status"].map((h) => (
                  <th key={h} className="px-4 py-3 text-left whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {batches.map((b) => (
                <tr key={b.id} onClick={() => nav(`/batches/${b.id}`)} className="border-t cursor-pointer hover:bg-[#FEF3C7]/50 transition-colors" data-testid={`batch-row-${b.id}`}>
                  <td className="px-4 py-3 font-semibold text-[#0F2942] whitespace-nowrap">{b.name}</td>
                  <td className="px-4 py-3 whitespace-nowrap">{b.farm_name}</td>
                  <td className="px-4 py-3 whitespace-nowrap">{b.placement_date}</td>
                  <td className="px-4 py-3 font-num">{fmtInt(b.totals.placed)}</td>
                  <td className="px-4 py-3 font-num">{fmtInt(b.totals.caught)}</td>
                  <td className="px-4 py-3 font-num">{fmt(b.totals.avg_weight, 3)}</td>
                  <td className="px-4 py-3 font-num font-bold">{fmt(b.totals.fcr, 3)}</td>
                  <td className="px-4 py-3 font-num font-bold text-[#0F2942]">{fmt(b.totals.cfcr, 3)}</td>
                  <td className="px-4 py-3 font-num">{fmt(b.totals.cage, 1)}</td>
                  <td className="px-4 py-3 font-num">{fmt(b.totals.liveability_pct, 1)}</td>
                  <td className="px-4 py-3"><span className={`text-[10px] font-bold uppercase px-2 py-1 rounded-full ${b.status === "active" ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-500"}`}>{b.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <HistoryImport open={histOpen} onOpenChange={setHistOpen} farms={farms} onSaved={() => setReload(reload + 1)} />
      <BatchDialog open={open} onOpenChange={setOpen} farms={farms} defaultFarmId={farmId !== "all" ? farmId : undefined} onSaved={(b) => nav(`/batches/${b.id}`)} />
    </div>
  );
}
