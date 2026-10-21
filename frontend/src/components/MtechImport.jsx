import { useState } from "react";
import { toast } from "sonner";
import { FileUp, Loader2, CheckCircle2 } from "lucide-react";
import { api, errMsg, fmtInt } from "../lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "./ui/dialog";
import { Button } from "./ui/button";

const FlockSummary = ({ r }) => (
  <div className="overflow-x-auto">
    <table className="w-full text-xs">
      <thead className="text-slate-400 uppercase text-[10px]"><tr><th className="text-left py-1">Shed</th><th className="text-right">Placed</th><th className="text-right">Morts+culls</th><th className="text-right">Inventory</th><th className="text-right">Days</th><th className="text-right">Placed on</th></tr></thead>
      <tbody>
        {r.sheds.map((s) => (
          <tr key={s.label} className="border-t" data-testid={`mtech-flock-shed-${s.label}`}>
            <td className="py-1 font-bold">{s.label}</td>
            <td className="text-right font-num">{fmtInt(s.placed)}</td>
            <td className="text-right font-num">{fmtInt(s.total_dead)}</td>
            <td className="text-right font-num">{fmtInt(s.inventory)}</td>
            <td className="text-right font-num">{s.days.length}</td>
            <td className="text-right">{s.placement_date}</td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
);

const FeedSummary = ({ r, entity, setEntity }) => {
  const e = r.entities.find((x) => x.entity === entity);
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {r.entities.map((x) => (
          <button key={x.entity} onClick={() => setEntity(x.entity)} data-testid={`mtech-entity-${x.entity}`}
            className={`px-3 py-2 rounded-xl border text-left text-xs transition-colors ${x.entity === entity ? "border-[#D4AF37] bg-[#FEF3C7]" : "hover:bg-slate-50"}`}>
            <div className="font-bold text-[#0F2942]">Entity {x.entity}</div>
            <div className="text-slate-500">{x.first_date} → {x.last_date} · {fmtInt(x.total_kg)} kg</div>
          </button>
        ))}
      </div>
      {e && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {Object.entries(e.by_type).map(([t, kg]) => (
            <div key={t} className="rounded-lg bg-slate-50 p-2"><div className="text-[10px] uppercase text-slate-500 font-bold">{t}</div><div className="font-num font-bold">{fmtInt(kg)}</div></div>
          ))}
        </div>
      )}
    </div>
  );
};

const FileResult = ({ r, entity, setEntity, onApply, applied, busy }) => (
  <div className="rounded-xl border p-4 space-y-3 rise" data-testid={`mtech-result-${r.type}`}>
    <div className="flex items-center justify-between gap-2">
      <div>
        <div className="text-[10px] font-bold uppercase tracking-wider text-[#D4AF37]">{r.type === "flock" ? "Flock Record Card" : "Farm Feed Transactions"}</div>
        <div className="text-sm font-semibold text-[#0F2942]">{r.filename}{r.entity ? ` · Entity ${r.entity}` : ""}</div>
      </div>
      {applied ? (
        <span className="flex items-center gap-1 text-emerald-700 text-sm font-semibold"><CheckCircle2 size={16} /> Imported</span>
      ) : (
        <Button onClick={onApply} disabled={busy || (r.type === "feed" && !entity)} className="rounded-full bg-[#D4AF37] hover:bg-[#c29d2c] text-[#0F2942] font-bold" data-testid={`mtech-apply-${r.type}`}>
          {busy ? <Loader2 size={16} className="animate-spin" /> : null} Import into batch
        </Button>
      )}
    </div>
    {r.type === "flock" ? <FlockSummary r={r} /> : <FeedSummary r={r} entity={entity} setEntity={setEntity} />}
  </div>
);

export const MtechImport = ({ open, onOpenChange, batch, onSaved }) => {
  const [results, setResults] = useState([]);
  const [entity, setEntity] = useState("");
  const [applied, setApplied] = useState({});
  const [busy, setBusy] = useState("");

  const onFiles = async (files) => {
    setBusy("parse");
    const out = [];
    for (const f of files) {
      const fd = new FormData();
      fd.append("file", f);
      try {
        const { data } = await api.post("/mtech/parse", fd);
        out.push(data);
      } catch (e) {
        toast.error(`${f.name}: ${errMsg(e)}`);
      }
    }
    const flock = out.find((r) => r.type === "flock");
    const feed = out.find((r) => r.type === "feed");
    if (feed) {
      const want = batch.entity || flock?.entity;
      setEntity(feed.entities.find((e) => e.entity === want)?.entity || feed.entities[0]?.entity || "");
    }
    setResults(out);
    setApplied({});
    setBusy("");
  };

  const apply = async (r, i) => {
    setBusy(`apply-${i}`);
    const body = r.type === "flock"
      ? { type: "flock", entity: r.entity, sheds: r.sheds }
      : { type: "feed", entity, deliveries: r.entities.find((e) => e.entity === entity).deliveries };
    try {
      await api.post(`/batches/${batch.id}/mtech`, body);
      toast.success(r.type === "flock" ? "Placements and daily morts imported" : "Feed deliveries imported");
      setApplied({ ...applied, [i]: true });
      onSaved();
    } catch (e) {
      toast.error(errMsg(e));
    } finally {
      setBusy("");
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl max-h-[92vh] overflow-y-auto" data-testid="mtech-import-dialog">
        <DialogHeader><DialogTitle className="font-display text-2xl">Import from MTech</DialogTitle></DialogHeader>
        <p className="text-sm text-slate-500 -mt-2">Upload the Flock Record Card (placements, daily morts, culls, weights) and/or Farm Feed Transactions PDFs. Importing again replaces the earlier MTech data for this batch.</p>
        <label className="flex flex-col items-start gap-2 border-2 border-dashed border-slate-300 rounded-xl p-6 cursor-pointer hover:border-[#D4AF37] transition-colors grain" data-testid="mtech-dropzone">
          {busy === "parse" ? <Loader2 className="animate-spin text-[#0F2942]" /> : <FileUp className="text-[#0F2942]" />}
          <span className="font-semibold text-[#0F2942]">{busy === "parse" ? "Reading PDFs…" : "Choose MTech PDF files"}</span>
          <span className="text-xs text-slate-500">You can pick both files at once.</span>
          <input type="file" accept="application/pdf" multiple className="hidden" onChange={(e) => onFiles([...e.target.files])} data-testid="mtech-file-input" />
        </label>
        <div className="space-y-3">
          {results.map((r, i) => (
            <FileResult key={i} r={r} entity={entity} setEntity={setEntity} applied={applied[i]} busy={busy === `apply-${i}`} onApply={() => apply(r, i)} />
          ))}
        </div>
      </DialogContent>
    </Dialog>
  );
};
