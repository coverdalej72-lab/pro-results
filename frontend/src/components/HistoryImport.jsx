import { useEffect, useState } from "react";
import { toast } from "sonner";
import { FileUp, Loader2 } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "./ui/dialog";
import { Input } from "./ui/input";
import { Label } from "./ui/label";
import { Button } from "./ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./ui/select";

const FIELDS = [
  ["name", "Batch no.", "text"], ["placement_date", "Placed date", "date"], ["placed", "Birds placed", "number"],
  ["first_catch", "Date 1st birds", "date"], ["last_catch", "Date last birds", "date"], ["caught", "Birds settled", "number"],
  ["total_kg", "Kg settled", "number"], ["avg_age", "Ave age (days)", "number"], ["card_morts", "Total cards morts", "number"],
  ["morts7_pct", "7 day mort %", "number"], ["feed_used", "Feed kilos used", "number"],
];
const REQUIRED = ["name", "placement_date", "placed", "caught", "total_kg", "feed_used"];
const NUMS = ["placed", "caught", "total_kg", "avg_age", "card_morts", "morts7_pct", "feed_used"];

export const HistoryImport = ({ open, onOpenChange, farms, onSaved }) => {
  const [f, setF] = useState({});
  const [farmId, setFarmId] = useState("");
  const [sheet, setSheet] = useState(null);
  const [busy, setBusy] = useState("");

  useEffect(() => {
    if (open) {
      setF({});
      setSheet(null);
      setFarmId(farms[0]?.id || "");
    }
  }, [open, farms]);

  const onFile = async (file) => {
    if (!file) return;
    setBusy("read");
    const fd = new FormData();
    fd.append("file", file);
    try {
      const { data } = await api.post("/history/parse", fd);
      const next = {};
      const toIso = (v) => {
        const m = String(v).match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
        if (m) return `${m[3]}-${m[2].padStart(2, "0")}-${m[1].padStart(2, "0")}`;
        return /^\d{4}-\d{2}-\d{2}/.test(String(v)) ? String(v).slice(0, 10) : "";
      };
      FIELDS.forEach(([k, , t]) => { if (data[k] != null) next[k] = t === "date" ? toIso(data[k]) : data[k]; });
      if (data.batch) next.name = data.batch;
      setF((prev) => ({ ...prev, ...Object.fromEntries(Object.entries(next).filter(([, v]) => v !== "")) }));
      setSheet(data);
      const match = farms.find((x) => data.farm && x.name.trim().toLowerCase() === String(data.farm).trim().toLowerCase());
      if (match) setFarmId(match.id);
      toast.success("Sheet read. Check the numbers, then save.");
    } catch (e) {
      toast.error(errMsg(e));
    } finally {
      setBusy("");
    }
  };

  const save = async () => {
    const body = { farm_id: farmId };
    FIELDS.forEach(([k]) => {
      const v = f[k];
      body[k] = v === "" || v == null ? null : NUMS.includes(k) ? Number(v) : String(v);
    });
    setBusy("save");
    try {
      await api.post("/history", body);
      toast.success(`Batch ${body.name} added to history`);
      onOpenChange(false);
      onSaved();
    } catch (e) {
      toast.error(errMsg(e));
    } finally {
      setBusy("");
    }
  };

  const ready = farmId && REQUIRED.every((k) => f[k] !== undefined && f[k] !== "" && f[k] !== null);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[92vh] overflow-y-auto" data-testid="history-import-dialog">
        <DialogHeader><DialogTitle className="font-display text-2xl">Add a past batch result</DialogTitle></DialogHeader>
        <p className="text-sm text-slate-500 -mt-2">Upload a photo, screenshot or PDF of the Baiada result sheet and AI fills it in, or type the numbers yourself.</p>
        <label className="flex flex-col items-start gap-2 border-2 border-dashed border-slate-300 rounded-xl p-5 cursor-pointer hover:border-[#D4AF37] transition-colors grain" data-testid="history-dropzone">
          {busy === "read" ? <Loader2 className="animate-spin text-[#0F2942]" /> : <FileUp className="text-[#0F2942]" />}
          <span className="font-semibold text-[#0F2942]">{busy === "read" ? "Reading result sheet…" : "Upload result sheet"}</span>
          <span className="text-xs text-slate-500">PNG, JPG or PDF</span>
          <input type="file" accept="image/png,image/jpeg,image/webp,application/pdf" className="hidden" onChange={(e) => onFile(e.target.files?.[0])} data-testid="history-file-input" />
        </label>
        <div className="grid sm:grid-cols-2 gap-3">
          <div className="sm:col-span-2">
            <Label>Farm</Label>
            <Select value={farmId} onValueChange={setFarmId}>
              <SelectTrigger data-testid="history-farm-select"><SelectValue placeholder="Choose farm" /></SelectTrigger>
              <SelectContent>{farms.map((x) => <SelectItem key={x.id} value={x.id}>{x.name}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          {FIELDS.map(([k, l, t]) => (
            <div key={k}>
              <Label>{l}{REQUIRED.includes(k) ? " *" : ""}</Label>
              <Input type={t} step="any" value={f[k] ?? ""} onChange={(e) => setF({ ...f, [k]: e.target.value })} data-testid={`history-${k}-input`} />
            </div>
          ))}
        </div>
        {sheet && (sheet.sheet_fcr || sheet.sheet_cfcr || sheet.sheet_cage) && (
          <div className="text-xs text-slate-500 bg-slate-50 border rounded-lg p-3" data-testid="history-sheet-values">
            On the sheet: FCR {sheet.sheet_fcr ?? "—"} · CFCR {sheet.sheet_cfcr ?? "—"} · Correct age {sheet.sheet_cage ?? "—"}. The app works these out from the numbers above using your farm settings.
          </div>
        )}
        <Button onClick={save} disabled={!ready || busy === "save"} className="rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E]" data-testid="history-save-btn">Save to history</Button>
      </DialogContent>
    </Dialog>
  );
};
