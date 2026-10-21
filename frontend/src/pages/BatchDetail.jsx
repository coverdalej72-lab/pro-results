import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { ClipboardPaste, Pencil, Trash2, ArrowLeft, FileUp } from "lucide-react";
import { api, errMsg, INTEGRATORS } from "../lib/api";
import { PageHeader } from "../components/StatCard";
import { BatchDialog } from "../components/BatchDialog";
import { CatchImport } from "../components/CatchImport";
import { MtechImport } from "../components/MtechImport";
import { ShedsTab } from "../components/batch/ShedsTab";
import { ResultsTab } from "../components/batch/ResultsTab";
import { CatchesTab } from "../components/batch/CatchesTab";
import { DailyTab } from "../components/batch/DailyTab";
import { FeedTab } from "../components/batch/FeedTab";
import { SettlementCard } from "../components/batch/SettlementCard";
import { OverlayCharts } from "../components/OverlayCharts";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import { Button } from "../components/ui/button";

export default function BatchDetail() {
  const { id } = useParams();
  const nav = useNavigate();
  const [data, setData] = useState(null);
  const [farms, setFarms] = useState([]);
  const [editOpen, setEditOpen] = useState(false);
  const [catchOpen, setCatchOpen] = useState(false);
  const [mtechOpen, setMtechOpen] = useState(false);

  const load = useCallback(() => {
    api.get(`/batches/${id}/results`).then((r) => setData(r.data)).catch(() => nav("/batches"));
  }, [id, nav]);
  useEffect(() => {
    load();
    api.get("/farms").then((r) => setFarms(r.data));
  }, [load]);

  if (!data) return <div className="text-slate-500">Loading…</div>;
  const { batch, farm } = data;

  const remove = async () => {
    if (!window.confirm("Delete this batch and all its records?")) return;
    try {
      await api.delete(`/batches/${id}`);
      toast.success("Batch deleted");
      nav("/batches");
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  if (batch.summary)
    return (
      <div>
        <button onClick={() => nav(-1)} className="flex items-center gap-1 text-sm text-slate-500 hover:text-[#0F2942] mb-3" data-testid="batch-back-btn"><ArrowLeft size={14} /> Back</button>
        <PageHeader eyebrow={`${farm.name} · past result · placed ${batch.placement_date}`} title={`Batch ${batch.name}`}>
          <Button variant="outline" onClick={remove} className="rounded-full h-11 text-red-600" data-testid="batch-delete-btn"><Trash2 size={16} /> Delete</Button>
        </PageHeader>
        <div className="grid xl:grid-cols-[380px_1fr] gap-6 items-start" data-testid="history-batch-view">
          <SettlementCard data={data} />
          <OverlayCharts batchId={batch.id} />
        </div>
      </div>
    );

  return (
    <div>
      <button onClick={() => nav(-1)} className="flex items-center gap-1 text-sm text-slate-500 hover:text-[#0F2942] mb-3" data-testid="batch-back-btn"><ArrowLeft size={14} /> Back</button>
      <PageHeader eyebrow={`${farm.name} · ${INTEGRATORS[farm.integrator]} · placed ${batch.placement_date}`} title={batch.name}>
        <Button onClick={() => setCatchOpen(true)} className="rounded-full h-11 bg-[#D4AF37] hover:bg-[#c29d2c] text-[#0F2942] font-bold" data-testid="batch-add-catch-btn"><ClipboardPaste size={16} /> Paste catch</Button>
        <Button variant="outline" onClick={() => setMtechOpen(true)} className="rounded-full h-11 border-[#0F2942]" data-testid="batch-mtech-import-btn"><FileUp size={16} /> Import MTech</Button>
        <Button variant="outline" onClick={() => setEditOpen(true)} className="rounded-full h-11" data-testid="batch-edit-btn"><Pencil size={16} /> Edit</Button>
        <Button variant="outline" onClick={remove} className="rounded-full h-11 text-red-600" data-testid="batch-delete-btn"><Trash2 size={16} /></Button>
      </PageHeader>
      <Tabs defaultValue="sheds">
        <TabsList className="rounded-full mb-6 h-auto flex-wrap">
          {["sheds", "results", "catches", "daily", "feed"].map((t) => (
            <TabsTrigger key={t} value={t} className="rounded-full px-5 py-2 capitalize" data-testid={`batch-tab-${t}`}>{t === "daily" ? "Morts" : t}</TabsTrigger>
          ))}
        </TabsList>
        <TabsContent value="sheds"><ShedsTab data={data} onChange={load} /></TabsContent>
        <TabsContent value="results"><ResultsTab data={data} /></TabsContent>
        <TabsContent value="catches"><CatchesTab data={data} onChange={load} onAdd={() => setCatchOpen(true)} /></TabsContent>
        <TabsContent value="daily"><DailyTab data={data} onChange={load} /></TabsContent>
        <TabsContent value="feed"><FeedTab data={data} onChange={load} /></TabsContent>
      </Tabs>
      <BatchDialog open={editOpen} onOpenChange={setEditOpen} farms={farms} batch={batch} onSaved={load} />
      <MtechImport open={mtechOpen} onOpenChange={setMtechOpen} batch={batch} onSaved={load} />
      <CatchImport open={catchOpen} onOpenChange={setCatchOpen} batch={batch} shedLabels={batch.sheds.map((s) => s.label)} onSaved={load} />
    </div>
  );
}
