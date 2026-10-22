import { useState } from "react";
import { toast } from "sonner";
import { Plus, X } from "lucide-react";
import { api, errMsg, fmt, fmtInt, today } from "../../lib/api";

const AddCatch = ({ batch, shed, onChange }) => {
  const [open, setOpen] = useState(false);
  const [f, setF] = useState({ date: today(), age: "", birds: "", total_kg: "", estimate: "" });
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const save = async () => {
    const birds = parseInt(f.birds, 10);
    const kg = parseFloat(f.total_kg);
    if (!birds || !kg) return toast.error("Enter birds and total kg");
    try {
      const { data } = await api.post(`/batches/${batch.id}/catches`, { rows: [{
        date: f.date, shed: String(shed.label), age: f.age === "" ? null : parseFloat(f.age), birds, total_kg: kg,
        estimate: f.estimate === "" ? null : parseFloat(f.estimate), actual: Math.round((kg / birds) * 1000) / 1000,
      }] });
      if (data.inserted) {
        toast.success(`Catch added to shed ${shed.label}`);
        setF({ ...f, birds: "", total_kg: "", estimate: "" });
        setOpen(false);
        onChange();
      } else toast.warning("That catch is already saved for this shed");
    } catch (e) {
      toast.error(errMsg(e));
    }
  };
  if (!open)
    return (
      <button onClick={() => setOpen(true)} className="w-full mt-2 flex items-center justify-center gap-1 rounded-lg border border-dashed border-slate-300 py-2 text-xs font-semibold text-[#0F2942] hover:border-[#D4AF37] hover:bg-[#FEF3C7]/50 transition-colors" data-testid={`shed-card-add-catch-${shed.label}`}>
        <Plus size={14} /> Add catch
      </button>
    );
  const avg = parseInt(f.birds, 10) && parseFloat(f.total_kg) ? (parseFloat(f.total_kg) / parseInt(f.birds, 10)).toFixed(3) : "—";
  const inp = "h-9 w-full rounded-md border border-slate-200 px-2 text-sm font-num focus:outline-none focus:border-[#D4AF37]";
  return (
    <div className="mt-2 rounded-xl border bg-slate-50 p-2 space-y-2" data-testid={`shed-card-catch-form-${shed.label}`}>
      <div className="flex items-center justify-between">
        <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">New catch · avg {avg}</span>
        <button onClick={() => { setOpen(false); setF({ date: today(), age: "", birds: "", total_kg: "", estimate: "" }); }} className="text-slate-400 hover:text-slate-700" data-testid={`shed-card-catch-cancel-${shed.label}`}><X size={14} /></button>
      </div>
      <input type="date" className={inp} value={f.date} onChange={set("date")} data-testid={`shed-card-catch-date-${shed.label}`} />
      <div className="grid grid-cols-2 gap-2">
        <input type="number" inputMode="numeric" placeholder="Birds" className={inp} value={f.birds} onChange={set("birds")} data-testid={`shed-card-catch-birds-${shed.label}`} />
        <input type="number" inputMode="decimal" placeholder="Total kg" className={inp} value={f.total_kg} onChange={set("total_kg")} data-testid={`shed-card-catch-kg-${shed.label}`} />
        <input type="number" inputMode="numeric" placeholder="Age" className={inp} value={f.age} onChange={set("age")} data-testid={`shed-card-catch-age-${shed.label}`} />
        <input type="number" inputMode="decimal" step="0.01" placeholder="Estimate kg" className={inp} value={f.estimate} onChange={set("estimate")} data-testid={`shed-card-catch-estimate-${shed.label}`} />
      </div>
      <button onClick={save} className="w-full h-9 rounded-full bg-[#D4AF37] hover:bg-[#c29d2c] text-[#0F2942] text-sm font-bold transition-colors" data-testid={`shed-card-catch-save-${shed.label}`}>Save catch</button>
    </div>
  );
};

const key = (s) => String(s).trim().toLowerCase().replace("shed", "").trim();

const updateShed = async (batch, shed, patch, msg, onChange) => {
  const sheds = batch.sheds.map((s) => (key(s.label) === key(shed.label) ? { ...s, ...patch } : s));
  try {
    await api.put(`/batches/${batch.id}`, { ...batch, sheds });
    toast.success(msg);
    onChange();
  } catch (e) {
    toast.error(errMsg(e));
  }
};

const PlacedInput = ({ batch, shed, onChange }) => {
  const [v, setV] = useState(shed.placed || "");
  const save = async () => {
    const n = parseInt(v, 10) || 0;
    if (n === shed.placed) return;
    await updateShed(batch, shed, { birds_placed: n }, `Shed ${shed.label} placement saved`, onChange);
  };
  return (
    <input
      type="number"
      inputMode="numeric"
      value={v}
      placeholder="Enter"
      onChange={(e) => setV(e.target.value)}
      onBlur={save}
      onKeyDown={(e) => e.key === "Enter" && e.currentTarget.blur()}
      className="w-full bg-white/10 border border-white/20 rounded-lg px-2 py-0.5 font-num text-base font-bold text-white placeholder:text-slate-400 focus:outline-none focus:border-[#D4AF37]"
      data-testid={`shed-card-placed-input-${shed.label}`}
    />
  );
};

const ShedCard = ({ batch, shed, catches, onChange, i }) => (
  <div className="rise rounded-2xl border bg-white overflow-hidden flex flex-col" style={{ animationDelay: `${i * 40}ms` }} data-testid={`shed-card-${shed.label}`}>
    <div className="bg-[#0F2942] text-white p-3">
      <div className="flex items-center justify-between">
        <div className="font-display text-xl font-extrabold">Shed {shed.label}</div>
        <span className="text-[10px] font-bold uppercase tracking-wider text-[#D4AF37]">{catches.length} catch{catches.length === 1 ? "" : "es"}</span>
      </div>
      <div className="text-[10px] font-bold uppercase tracking-wider text-slate-300 mt-2 mb-1">Birds placed</div>
      <PlacedInput key={shed.placed} batch={batch} shed={shed} onChange={onChange} />
      <label className="flex items-center gap-2 mt-2 text-[11px] text-slate-200 cursor-pointer select-none">
        <input
          type="checkbox"
          className="accent-[#D4AF37] w-4 h-4"
          checked={!!batch.sheds.find((s) => key(s.label) === key(shed.label))?.done}
          disabled={batch.status === "closed"}
          onChange={(e) => updateShed(batch, shed, { done: e.target.checked }, e.target.checked ? `Shed ${shed.label} marked all caught` : `Shed ${shed.label} reopened`, onChange)}
          data-testid={`shed-card-done-${shed.label}`}
        />
        All caught (auto morts)
      </label>
    </div>
    <div className="grid grid-cols-3 gap-px bg-slate-100 text-center">
      {[[shed.morts_auto ? "Morts (auto)" : "Morts", fmtInt(shed.morts)], ["Caught", fmtInt(shed.caught)], ["Left", fmtInt(shed.remaining)], ["Avg wt", fmt(shed.avg_weight, 3)], ["Avg age", fmt(shed.avg_age, 1)], ["Liv %", fmt(shed.liveability_pct, 1)], ["MTech inv.", fmtInt(shed.inventory)], ["Last weigh", fmt(shed.last_weight, 3)], ["Weigh day", shed.last_weight_age ?? "—"]].map(([l, v]) => (
        <div key={l} className="bg-white py-1.5">
          <div className="text-[10px] uppercase tracking-wider text-slate-400 font-bold">{l}</div>
          <div className="font-num font-bold text-sm">{v}</div>
        </div>
      ))}
    </div>
    <div className="p-3 flex-1">
      {catches.length === 0 ? (
        <div className="text-xs text-slate-400 py-2" data-testid={`shed-card-no-catches-${shed.label}`}>No catches yet</div>
      ) : (
        <div className="max-h-40 overflow-y-auto">
        <table className="w-full text-xs">
          <thead className="text-slate-400 uppercase text-[10px]">
            <tr><th className="text-left py-1">Date</th><th className="text-right">Age</th><th className="text-right">Birds</th><th className="text-right">Avg</th><th className="text-right">Kg</th></tr>
          </thead>
          <tbody>
            {catches.map((c) => (
              <tr key={c.id} className="border-t" data-testid={`shed-card-catch-${c.id}`}>
                <td className="py-1.5 whitespace-nowrap">{c.date}</td>
                <td className="text-right font-num">{c.age ?? "—"}</td>
                <td className="text-right font-num">{fmtInt(c.birds)}</td>
                <td className="text-right font-num font-bold">{fmt(c.actual ?? c.total_kg / c.birds, 2)}</td>
                <td className="text-right font-num">{fmtInt(c.total_kg)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        </div>
      )}
      {batch.status === "active" && <AddCatch batch={batch} shed={shed} onChange={onChange} />}
    </div>
  </div>
);

export const ShedsTab = ({ data, onChange }) => {
  const { batch, sheds, catches } = data;
  return (
    <div className="grid sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4 min-[1700px]:grid-cols-5 gap-3" data-testid="shed-cards-grid">
      {sheds.map((s, i) => (
        <ShedCard key={s.label} i={i} batch={batch} shed={s} catches={catches.filter((c) => key(c.shed) === key(s.label))} onChange={onChange} />
      ))}
    </div>
  );
};
