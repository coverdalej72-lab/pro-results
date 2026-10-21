import { useState } from "react";
import { toast } from "sonner";
import { api, errMsg, fmt, fmtInt } from "../../lib/api";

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
      className="w-full bg-white/10 border border-white/20 rounded-lg px-2 py-1 font-num text-xl font-bold text-white placeholder:text-slate-400 focus:outline-none focus:border-[#D4AF37]"
      data-testid={`shed-card-placed-input-${shed.label}`}
    />
  );
};

const ShedCard = ({ batch, shed, catches, onChange, i }) => (
  <div className="rise rounded-2xl border bg-white overflow-hidden flex flex-col" style={{ animationDelay: `${i * 40}ms` }} data-testid={`shed-card-${shed.label}`}>
    <div className="bg-[#0F2942] text-white p-4">
      <div className="flex items-center justify-between">
        <div className="font-display text-2xl font-extrabold">Shed {shed.label}</div>
        <span className="text-[10px] font-bold uppercase tracking-wider text-[#D4AF37]">{catches.length} catch{catches.length === 1 ? "" : "es"}</span>
      </div>
      <div className="text-[10px] font-bold uppercase tracking-wider text-slate-300 mt-3 mb-1">Birds placed</div>
      <PlacedInput key={shed.placed} batch={batch} shed={shed} onChange={onChange} />
      <label className="flex items-center gap-2 mt-3 text-xs text-slate-200 cursor-pointer select-none">
        <input
          type="checkbox"
          className="accent-[#D4AF37] w-4 h-4"
          checked={!!batch.sheds.find((s) => key(s.label) === key(shed.label))?.done}
          disabled={batch.status === "closed"}
          onChange={(e) => updateShed(batch, shed, { done: e.target.checked }, e.target.checked ? `Shed ${shed.label} marked all caught` : `Shed ${shed.label} reopened`, onChange)}
          data-testid={`shed-card-done-${shed.label}`}
        />
        All caught (work out morts automatically)
      </label>
    </div>
    <div className="grid grid-cols-3 gap-px bg-slate-100 text-center">
      {[[shed.morts_auto ? "Morts (auto)" : "Morts", fmtInt(shed.morts)], ["Caught", fmtInt(shed.caught)], ["Left", fmtInt(shed.remaining)], ["Avg wt", fmt(shed.avg_weight, 3)], ["Avg age", fmt(shed.avg_age, 1)], ["Liv %", fmt(shed.liveability_pct, 1)], ["MTech inv.", fmtInt(shed.inventory)], ["Last weigh", fmt(shed.last_weight, 3)], ["Weigh day", shed.last_weight_age ?? "—"]].map(([l, v]) => (
        <div key={l} className="bg-white py-2">
          <div className="text-[10px] uppercase tracking-wider text-slate-400 font-bold">{l}</div>
          <div className="font-num font-bold text-sm">{v}</div>
        </div>
      ))}
    </div>
    <div className="p-3 flex-1">
      {catches.length === 0 ? (
        <div className="text-xs text-slate-400 py-2" data-testid={`shed-card-no-catches-${shed.label}`}>No catches yet</div>
      ) : (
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
      )}
    </div>
  </div>
);

export const ShedsTab = ({ data, onChange }) => {
  const { batch, sheds, catches } = data;
  return (
    <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4" data-testid="shed-cards-grid">
      {sheds.map((s, i) => (
        <ShedCard key={s.label} i={i} batch={batch} shed={s} catches={catches.filter((c) => key(c.shed) === key(s.label))} onChange={onChange} />
      ))}
    </div>
  );
};
