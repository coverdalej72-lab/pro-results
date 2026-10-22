import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Plus, Pencil, Trash2 } from "lucide-react";
import { api, errMsg, INTEGRATORS } from "../lib/api";
import { Empty } from "../components/StatCard";
import { FarmDialog } from "../components/FarmDialog";
import { Button } from "../components/ui/button";

export default function Farms() {
  const [farms, setFarms] = useState([]);
  const [open, setOpen] = useState(false);
  const [edit, setEdit] = useState(null);

  const load = () => api.get("/farms").then((r) => setFarms(r.data));
  useEffect(() => {
    load();
  }, []);

  const remove = async (f) => {
    if (!window.confirm(`Delete ${f.name} and all its batches?`)) return;
    try {
      await api.delete(`/farms/${f.id}`);
      toast.success("Farm deleted");
      load();
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  const openNew = () => {
    setEdit(null);
    setOpen(true);
  };

  return (
    <div>
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-5">
        <div>
          <h2 className="font-display text-2xl font-extrabold text-[#0F2942]">Farms & sheds</h2>
          <p className="text-sm text-slate-500">Add farms, set sheds and areas, and the CFCR / correct age settings for each farm.</p>
        </div>
        <Button onClick={openNew} className="rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E] w-fit" data-testid="farms-new-btn"><Plus size={16} /> New farm</Button>
      </div>
      {farms.length === 0 ? (
        <Empty testId="farms-empty" title="No farms yet" text="Add a farm with any number of sheds. Pick Baiada or Inghams so results show the right headline numbers." />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {farms.map((f, i) => (
            <div key={f.id} className="rise rounded-2xl border bg-white p-6" style={{ animationDelay: `${i * 60}ms` }} data-testid={`farm-card-${f.id}`}>
              <div className="flex items-start justify-between">
                <div>
                  <div className="text-[11px] font-bold uppercase tracking-wider text-[#D4AF37]">{INTEGRATORS[f.integrator]}</div>
                  <div className="font-display text-2xl font-bold text-[#0F2942]">{f.name}</div>
                  <div className="text-xs text-slate-500 mt-1">Corrected to {f.std_weight} kg · CFCR factor {f.cfcr_factor} · age growth {f.cage_gain ?? 0.074} kg/day{f.target_fcr ? ` · target FCR ${f.target_fcr}` : ""}</div>
                </div>
                <div className="flex gap-1">
                  <button onClick={() => { setEdit(f); setOpen(true); }} className="p-2 rounded-full hover:bg-slate-100" data-testid={`farm-edit-${f.id}`}><Pencil size={16} /></button>
                  <button onClick={() => remove(f)} className="p-2 rounded-full hover:bg-red-50 text-red-600" data-testid={`farm-delete-${f.id}`}><Trash2 size={16} /></button>
                </div>
              </div>
              <div className="flex flex-wrap gap-2 mt-4">
                {f.sheds.map((s) => (
                  <span key={s.label} className="px-3 py-1.5 rounded-lg bg-slate-50 border text-xs font-semibold text-slate-700">
                    Shed {s.label}{s.area_m2 ? <span className="text-slate-400 font-normal"> · {s.area_m2}m²</span> : null}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
      <FarmDialog open={open} onOpenChange={setOpen} farm={edit} onSaved={load} />
    </div>
  );
}
