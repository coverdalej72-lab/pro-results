import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Trash2 } from "lucide-react";
import { api, errMsg, fmtInt, today } from "../../lib/api";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { Button } from "../ui/button";

export const DailyTab = ({ data, onChange }) => {
  const { batch, logs } = data;
  const [date, setDate] = useState(today());
  const [vals, setVals] = useState({});

  useEffect(() => {
    const v = {};
    logs.filter((l) => l.date === date).forEach((l) => { v[l.shed] = { morts: l.morts, culls: l.culls }; });
    setVals(v);
  }, [date, logs]);

  const set = (shed, k, val) => setVals({ ...vals, [shed]: { ...(vals[shed] || {}), [k]: val } });

  const save = async () => {
    const entries = batch.sheds.map((s) => ({ shed: s.label, morts: parseInt(vals[s.label]?.morts, 10) || 0, culls: parseInt(vals[s.label]?.culls, 10) || 0 }));
    try {
      await api.post(`/batches/${batch.id}/daily`, { date, entries });
      toast.success(`Saved morts for ${date}`);
      onChange();
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  const removeDay = async (d) => {
    await api.delete(`/batches/${batch.id}/daily/${d}`);
    onChange();
  };

  const days = [...new Set(logs.map((l) => l.date))].sort().reverse();
  const dayTotal = (d) => logs.filter((l) => l.date === d).reduce((a, l) => a + l.morts + l.culls, 0);

  return (
    <div className="grid lg:grid-cols-5 gap-6">
      <div className="lg:col-span-3 rounded-2xl border bg-white p-5">
        <div className="flex items-end gap-3 mb-4">
          <div><Label>Date</Label><Input type="date" value={date} onChange={(e) => setDate(e.target.value)} data-testid="daily-date-input" /></div>
        </div>
        <div className="hidden sm:grid grid-cols-2 gap-2 mb-1 text-[11px] font-bold uppercase tracking-wider text-slate-400">
          {[0, 1].map((i) => <div key={i} className="flex gap-2 px-2"><span className="w-20">Shed</span><span className="flex-1">Morts</span><span className="flex-1">Culls</span></div>)}
        </div>
        <div className="grid sm:grid-cols-2 gap-2">
          {batch.sheds.map((s) => (
            <div key={s.label} className="flex items-center gap-2 border rounded-xl p-2 bg-slate-50">
              <span className="font-bold text-[#0F2942] w-20 shrink-0 text-sm whitespace-nowrap">Shed {s.label}</span>
              <Input className="h-11 bg-white" type="number" inputMode="numeric" placeholder="Morts" value={vals[s.label]?.morts ?? ""} onChange={(e) => set(s.label, "morts", e.target.value)} data-testid={`daily-morts-${s.label}`} />
              <Input className="h-11 bg-white" type="number" inputMode="numeric" placeholder="Culls" value={vals[s.label]?.culls ?? ""} onChange={(e) => set(s.label, "culls", e.target.value)} data-testid={`daily-culls-${s.label}`} />
            </div>
          ))}
        </div>
        <Button onClick={save} className="mt-4 rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E]" data-testid="daily-save-btn">Save day</Button>
      </div>
      <div className="lg:col-span-2 rounded-2xl border bg-white p-5">
        <div className="font-display font-bold text-lg text-[#0F2942] mb-3">Logged days</div>
        {days.length === 0 && <div className="text-sm text-slate-400" data-testid="daily-empty">Nothing logged yet.</div>}
        <div className="divide-y max-h-96 overflow-y-auto">
          {days.map((d) => (
            <div key={d} className="flex items-center justify-between py-2" data-testid={`daily-day-${d}`}>
              <button className="text-sm hover:underline" onClick={() => setDate(d)}>{d}</button>
              <div className="flex items-center gap-2">
                <span className="font-num text-sm font-bold">{fmtInt(dayTotal(d))}</span>
                <button onClick={() => removeDay(d)} className="p-1 text-slate-400 hover:text-red-600" data-testid={`daily-delete-${d}`}><Trash2 size={14} /></button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
