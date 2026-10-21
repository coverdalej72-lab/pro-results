import { useState } from "react";
import { toast } from "sonner";
import { ClipboardPaste, ImageUp, Sparkles, Trash2, Loader2 } from "lucide-react";
import { api, errMsg, today } from "../lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "./ui/dialog";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./ui/tabs";
import { Textarea } from "./ui/textarea";
import { Input } from "./ui/input";
import { Label } from "./ui/label";
import { Button } from "./ui/button";

const COLS = [
  ["shed", "Shed"], ["age", "Age"], ["birds", "Birds"], ["estimate", "Est."], ["actual", "Actual"], ["total_kg", "Total kg"],
];

const toB64 = (file) =>
  new Promise((res, rej) => {
    const r = new FileReader();
    r.onload = () => res(r.result);
    r.onerror = rej;
    r.readAsDataURL(file);
  });

export const CatchImport = ({ open, onOpenChange, batch, shedLabels, existing = [], onSaved }) => {
  const [text, setText] = useState("");
  const [rows, setRows] = useState([]);
  const [date, setDate] = useState(today());
  const [busy, setBusy] = useState("");
  const [preview, setPreview] = useState(null);

  const take = (data) => {
    if (data.date) setDate(data.date);
    setRows(data.rows);
    if (!data.rows.length) toast.error("No catch rows found. Try 'Read with AI'.");
    else toast.success(`Found ${data.rows.length} shed rows`);
  };

  const run = async (kind, payload, aiFallback = false) => {
    setBusy(kind);
    try {
      const { data } = await api.post(kind === "text" ? "/catches/parse-text" : "/catches/parse-ai", payload);
      if (aiFallback && !data.rows.length) {
        setBusy("");
        return run("ai", payload);
      }
      take(data);
    } catch (e) {
      toast.error(errMsg(e));
    } finally {
      setBusy("");
    }
  };

  const onPasteText = (e) => {
    const pasted = e.clipboardData?.getData("text/plain");
    if (!pasted) return;
    e.preventDefault();
    e.stopPropagation();
    setText(pasted);
    run("text", { text: pasted }, true);
  };

  const onFile = async (file) => {
    if (!file) return;
    const b64 = await toB64(file);
    setPreview(b64);
    run("ai", { image_base64: b64 });
  };

  const onPasteImage = (e) => {
    if (e.clipboardData?.getData("text/plain")) return;
    const item = [...(e.clipboardData?.items || [])].find((i) => i.type.startsWith("image/"));
    if (item) {
      e.preventDefault();
      onFile(item.getAsFile());
    }
  };

  const setCell = (i, k, v) => setRows(rows.map((r, j) => (j === i ? { ...r, [k]: v } : r)));
  const unknown = (s) => shedLabels.length && !shedLabels.map(String).includes(String(s));
  const normShed = (s) => {
    const t = String(s).trim().toLowerCase().replace("shed", "").replace("#", "").trim();
    const n = Number(t);
    return t !== "" && Number.isFinite(n) && Number.isInteger(n) ? String(n) : t;
  };
  const dupKey = (r) => `${normShed(r.shed)}|${parseInt(r.birds, 10)}|${Math.round(parseFloat(r.total_kg) * 10)}`;
  const saved = new Set(existing.map(dupKey));
  const firstIdx = new Map();
  rows.forEach((r, i) => { if (!firstIdx.has(dupKey(r))) firstIdx.set(dupKey(r), i); });
  const isDupAt = (r, i) => saved.has(dupKey(r)) || firstIdx.get(dupKey(r)) !== i;
  const newRows = rows.filter((r, i) => !isDupAt(r, i));
  const dupCount = rows.length - newRows.length;

  const save = async () => {
    const body = {
      rows: rows.map((r) => ({
        date, grower: r.grower || "", shed: String(r.shed),
        age: r.age === "" || r.age == null ? null : parseFloat(r.age),
        birds: parseInt(r.birds, 10) || 0,
        estimate: r.estimate === "" || r.estimate == null ? null : parseFloat(r.estimate),
        actual: r.actual === "" || r.actual == null ? null : parseFloat(r.actual),
        total_kg: parseFloat(r.total_kg) || 0,
      })),
    };
    try {
      const { data } = await api.post(`/batches/${batch.id}/catches`, body);
      if (data.inserted) toast.success(`Saved ${data.inserted} catch row${data.inserted === 1 ? "" : "s"}${data.skipped ? `, skipped ${data.skipped} already saved` : ""}`);
      else toast.warning("All these rows were already saved, nothing added");
      setRows([]); setText(""); setPreview(null);
      onOpenChange(false);
      onSaved();
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-3xl max-h-[92vh] overflow-y-auto" data-testid="catch-import-dialog" onPaste={onPasteImage}>
        <DialogHeader><DialogTitle className="font-display text-2xl">Add catch from weighbridge</DialogTitle></DialogHeader>
        <Tabs defaultValue="paste">
          <TabsList className="rounded-full">
            <TabsTrigger value="paste" className="rounded-full" data-testid="catch-tab-paste"><ClipboardPaste size={14} className="mr-1" /> Paste email</TabsTrigger>
            <TabsTrigger value="image" className="rounded-full" data-testid="catch-tab-image"><ImageUp size={14} className="mr-1" /> Screenshot</TabsTrigger>
          </TabsList>
          <TabsContent value="paste" className="space-y-3">
            <Textarea rows={7} className="font-num text-xs" placeholder={"Copy the table from the weighbridge email and paste it here (Ctrl/Cmd+V or long-press > Paste)\n\nGROWER  SHED #  AGE  BIRD #  ESTIMATE  ACTUAL  TOTAL KG\nDouble B  2  43  4224  3.10  2.77  11711"} value={text} onChange={(e) => setText(e.target.value)} onPaste={onPasteText} data-testid="catch-paste-textarea" />
            <div className="text-xs text-slate-500">Paste and the table is read straight away. You can also type or edit it, then press Read table.</div>
            <div className="flex flex-wrap gap-2">
              <Button onClick={() => run("text", { text })} disabled={!text || !!busy} className="rounded-full bg-[#0F2942] hover:bg-[#173A5E]" data-testid="catch-parse-text-btn">
                {busy === "text" ? <Loader2 className="animate-spin" size={16} /> : <ClipboardPaste size={16} />} Read table
              </Button>
              <Button variant="outline" onClick={() => run("ai", { text })} disabled={!text || !!busy} className="rounded-full border-[#D4AF37]" data-testid="catch-parse-text-ai-btn">
                {busy === "ai" ? <Loader2 className="animate-spin" size={16} /> : <Sparkles size={16} className="text-[#D4AF37]" />} Read with AI
              </Button>
            </div>
            <div className="text-xs text-slate-500">If the numbers come out in the wrong columns, use Read with AI.</div>
          </TabsContent>
          <TabsContent value="image" className="space-y-3">
            <label className="flex flex-col items-start gap-2 border-2 border-dashed border-slate-300 rounded-xl p-6 cursor-pointer hover:border-[#D4AF37] transition-colors grain" data-testid="catch-image-dropzone">
              <ImageUp className="text-[#0F2942]" />
              <span className="font-semibold text-[#0F2942]">Upload a screenshot of the catch email</span>
              <span className="text-xs text-slate-500">or press Ctrl/Cmd+V to paste an image. AI reads the numbers.</span>
              <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden" onChange={(e) => onFile(e.target.files?.[0])} data-testid="catch-image-input" />
            </label>
            {busy === "ai" && <div className="flex items-center gap-2 text-sm text-slate-600" data-testid="catch-ai-reading"><Loader2 className="animate-spin" size={16} /> Reading screenshot…</div>}
            {preview && <img src={preview} alt="catch" className="max-h-40 rounded-lg border" />}
          </TabsContent>
        </Tabs>

        {rows.length > 0 && (
          <div className="space-y-3 rise" data-testid="catch-preview">
            <div className="flex items-end gap-3">
              <div><Label>Catch date</Label><Input type="date" value={date} onChange={(e) => setDate(e.target.value)} data-testid="catch-date-input" /></div>
              <div className="text-xs text-slate-500 pb-2">Check the numbers, edit anything, then save.</div>
            </div>
            <div className="overflow-x-auto border rounded-xl">
              <table className="w-full text-sm">
                <thead className="bg-[#0F2942] text-white text-xs uppercase">
                  <tr>{COLS.map(([, l]) => <th key={l} className="px-2 py-2 text-left">{l}</th>)}<th /></tr>
                </thead>
                <tbody>
                  {rows.map((r, i) => (
                    <tr key={i} className={`border-t ${isDupAt(r, i) ? "bg-red-50 opacity-70" : unknown(r.shed) ? "bg-amber-50" : ""}`} data-testid={`catch-preview-row-${i}`}>
                      {COLS.map(([k]) => (
                        <td key={k} className="px-1 py-1">
                          <Input className="h-8 font-num text-xs min-w-[64px]" value={r[k] ?? ""} onChange={(e) => setCell(i, k, e.target.value)} data-testid={`catch-cell-${i}-${k}`} />
                        </td>
                      ))}
                      <td><button onClick={() => setRows(rows.filter((_, j) => j !== i))} className="p-2 text-slate-400 hover:text-red-600" data-testid={`catch-remove-row-${i}`}><Trash2 size={14} /></button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {dupCount > 0 && <div className="text-xs text-red-700 font-semibold" data-testid="catch-duplicate-warning">{dupCount} row{dupCount === 1 ? " is" : "s are"} already saved or repeated (red) and will be skipped.</div>}
            {rows.some((r) => unknown(r.shed)) && <div className="text-xs text-amber-700" data-testid="catch-unknown-shed-warning">Highlighted rows have a shed number not in this batch.</div>}
            <Button onClick={save} disabled={!newRows.length} className="rounded-full h-11 bg-[#D4AF37] hover:bg-[#c29d2c] text-[#0F2942] font-bold" data-testid="catch-save-btn">{newRows.length ? `Save ${newRows.length} new row${newRows.length === 1 ? "" : "s"} to ${batch?.name}` : "Already saved, nothing new"}</Button>
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};
