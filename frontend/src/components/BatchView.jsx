import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { ClipboardPaste, Pencil, Trash2, ArrowLeft, FileUp, Flag, RotateCcw } from "lucide-react";
import { api, errMsg, INTEGRATORS } from "../lib/api";
import { PageHeader } from "./StatCard";
import { BatchDialog } from "./BatchDialog";
import { CatchImport } from "./CatchImport";
import { MtechImport } from "./MtechImport";
import { ShedsTab } from "./batch/ShedsTab";
import { ShedRanking } from "./batch/ShedRanking";
import { ResultsTab } from "./batch/ResultsTab";
import { CatchesTab } from "./batch/CatchesTab";
import { DailyTab } from "./batch/DailyTab";
import { FeedTab } from "./batch/FeedTab";
import { SettlementCard } from "./batch/SettlementCard";
import { OverlayCharts } from "./OverlayCharts";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./ui/tabs";
import { Button } from "./ui/button";

const Back = () => {
  const nav = useNavigate();
  return <button onClick={() => nav(-1)} className="flex items-center gap-1 text-sm text-slate-500 hover:text-[#0F2942] mb-3" data-testid="batch-back-btn"><ArrowLeft size={14} /> Back</button>;
};

const Section = ({ title, id, children }) => (
  <section data-testid={`overview-section-${id}`}>
    <h2 className="font-display text-2xl font-extrabold text-[#0F2942] mb-4 flex items-center gap-3">
      <span className="w-1.5 h-7 rounded-full bg-[#D4AF37]" />{title}
    </h2>
    {children}
  </section>
);

export const BatchView = ({ id, embedded = false, eyebrowPrefix = "" }) => {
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

  const setStatus = async (status) => {
    if (status === "closed" && !window.confirm(`Mark ${batch.name} as finished? It will move to Batches history and morts are worked out from birds placed minus caught.`)) return;
    try {
      await api.put(`/batches/${id}`, { ...batch, status });
      toast.success(status === "closed" ? `${batch.name} finished and moved to Batches` : `${batch.name} reopened`);
      if (status === "closed") nav("/batches");
      else load();
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  if (batch.summary)
    return (
      <div>
        <Back />
        <PageHeader eyebrow={`${farm.name} · past result · placed ${batch.placement_date}`} title={`Batch ${batch.name}`}>
          <Button variant="outline" onClick={remove} className="rounded-full h-11 text-red-600" data-testid="batch-delete-btn"><Trash2 size={16} /> Delete</Button>
        </PageHeader>
        <div className="grid xl:grid-cols-[380px_1fr] gap-6 items-start" data-testid="history-batch-view">
          <SettlementCard data={data} />
          <OverlayCharts batchId={batch.id} />
        </div>
      </div>
    );

  const active = batch.status === "active";
  return (
    <div data-testid={embedded ? "home-current-batch" : "batch-detail"}>
      {!embedded && <Back />}
      <PageHeader eyebrow={`${eyebrowPrefix}${farm.name} · ${INTEGRATORS[farm.integrator] || farm.integrator || ""} · placed ${batch.placement_date}${active ? "" : " · finished"}`} title={batch.name}>
        <Button onClick={() => setCatchOpen(true)} className="rounded-full h-11 bg-[#D4AF37] hover:bg-[#c29d2c] text-[#0F2942] font-bold" data-testid="batch-add-catch-btn"><ClipboardPaste size={16} /> Paste catch</Button>
        <Button variant="outline" onClick={() => setMtechOpen(true)} className="rounded-full h-11 border-[#0F2942]" data-testid="batch-mtech-import-btn"><FileUp size={16} /> Import MTech</Button>
        {active ? (
          <Button onClick={() => setStatus("closed")} className="rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E]" data-testid="batch-finish-btn"><Flag size={16} /> Batch finished</Button>
        ) : (
          <Button variant="outline" onClick={() => setStatus("active")} className="rounded-full h-11" data-testid="batch-reopen-btn"><RotateCcw size={16} /> Reopen</Button>
        )}
        <Button variant="outline" onClick={() => setEditOpen(true)} className="rounded-full h-11" data-testid="batch-edit-btn"><Pencil size={16} /> Edit</Button>
        <Button variant="outline" onClick={remove} className="rounded-full h-11 text-red-600" data-testid="batch-delete-btn"><Trash2 size={16} /></Button>
      </PageHeader>
      <Tabs defaultValue="overview">
        <TabsList className="rounded-full mb-6 h-auto max-w-full overflow-x-auto flex-nowrap justify-start">
          {[["overview", "Sheds, results & feed"], ["catches", "Catches"], ["daily", "Morts"]].map(([t, l]) => (
            <TabsTrigger key={t} value={t} className="rounded-full px-5 py-2 whitespace-nowrap" data-testid={`batch-tab-${t}`}>{l}</TabsTrigger>
          ))}
        </TabsList>
        <TabsContent value="overview">
          <div className="space-y-12" data-testid="batch-overview">
            <Section title="Results" id="results">
              <ResultsTab data={data} afterStats={<div className="space-y-8"><ShedRanking data={data} /><div data-testid="overview-section-sheds"><h3 className="font-display text-xl font-bold text-[#0F2942] mb-3">Sheds</h3><ShedsTab data={data} onChange={load} /></div></div>} />
            </Section>
            <Section title="Feed" id="feed"><FeedTab data={data} onChange={load} /></Section>
          </div>
        </TabsContent>
        <TabsContent value="catches"><CatchesTab data={data} onChange={load} onAdd={() => setCatchOpen(true)} /></TabsContent>
        <TabsContent value="daily"><DailyTab data={data} onChange={load} /></TabsContent>
      </Tabs>
      <BatchDialog open={editOpen} onOpenChange={setEditOpen} farms={farms} batch={batch} onSaved={load} />
      <MtechImport open={mtechOpen} onOpenChange={setMtechOpen} batch={batch} onSaved={load} />
      <CatchImport open={catchOpen} onOpenChange={setCatchOpen} batch={batch} shedLabels={batch.sheds.map((s) => s.label)} existing={data.catches} onSaved={load} />
    </div>
  );
};
