import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Plus, Trash2 } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "./ui/dialog";
import { Input } from "./ui/input";
import { Label } from "./ui/label";
import { Button } from "./ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./ui/select";

const blank = { name: "", integrator: "baiada", sheds: [{ label: "1", area_m2: "" }], std_weight: 2.45, cfcr_factor: 0.27, cage_gain: 0.074, target_fcr: "" };

export const FarmDialog = ({ open, onOpenChange, farm, onSaved }) => {
  const [f, setF] = useState(blank);
  const [count, setCount] = useState("");
  const { user } = useAuth();
  useEffect(() => {
    if (open) setF(farm ? { ...farm, cage_gain: farm.cage_gain ?? 0.074, target_fcr: farm.target_fcr ?? "" } : { ...blank, integrator: user?.integrator || "baiada" });
  }, [open, farm, user]);

  const setShed = (i, k, v) => setF({ ...f, sheds: f.sheds.map((s, j) => (j === i ? { ...s, [k]: v } : s)) });
  const makeSheds = () => {
    const n = parseInt(count, 10);
    if (n > 0) setF({ ...f, sheds: Array.from({ length: n }, (_, i) => ({ label: String(i + 1), area_m2: f.sheds[i]?.area_m2 || "" })) });
  };

  const save = async () => {
    const body = {
      ...f,
      std_weight: parseFloat(f.std_weight) || 2.45,
      cfcr_factor: parseFloat(f.cfcr_factor) || 0.27,
      cage_gain: parseFloat(f.cage_gain) || 0.074,
      target_fcr: f.target_fcr === "" ? null : parseFloat(f.target_fcr),
      sheds: f.sheds.filter((s) => s.label).map((s) => ({ label: String(s.label), area_m2: s.area_m2 === "" ? null : parseFloat(s.area_m2) })),
    };
    try {
      if (farm) await api.put(`/farms/${farm.id}`, body);
      else await api.post("/farms", body);
      toast.success("Farm saved");
      onOpenChange(false);
      onSaved();
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto" data-testid="farm-dialog">
        <DialogHeader><DialogTitle className="font-display text-2xl">{farm ? "Edit farm" : "New farm"}</DialogTitle></DialogHeader>
        <div className="grid sm:grid-cols-2 gap-4">
          <div><Label>Farm name</Label><Input value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} data-testid="farm-name-input" /></div>
          <div>
            <Label>Integrator</Label>
            <Select value={f.integrator} onValueChange={(v) => setF({ ...f, integrator: v })}>
              <SelectTrigger data-testid="farm-integrator-select"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="baiada" data-testid="integrator-option-baiada">Baiada</SelectItem>
                <SelectItem value="inghams" data-testid="integrator-option-inghams">Inghams</SelectItem>
                <SelectItem value="other" data-testid="integrator-option-other">Other</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div><Label>CFCR standard weight (kg)</Label><Input type="number" step="0.01" value={f.std_weight} onChange={(e) => setF({ ...f, std_weight: e.target.value })} data-testid="farm-std-weight-input" /></div>
          <div><Label>CFCR factor (per kg)</Label><Input type="number" step="0.0001" value={f.cfcr_factor} onChange={(e) => setF({ ...f, cfcr_factor: e.target.value })} data-testid="farm-cfcr-factor-input" /></div>
          <div><Label>Correct age growth (kg/day)</Label><Input type="number" step="0.001" value={f.cage_gain ?? 0.074} onChange={(e) => setF({ ...f, cage_gain: e.target.value })} data-testid="farm-cage-gain-input" /></div>
          <div><Label>Target FCR (optional)</Label><Input type="number" step="0.01" value={f.target_fcr} onChange={(e) => setF({ ...f, target_fcr: e.target.value })} data-testid="farm-target-fcr-input" /></div>
        </div>
        <div className="mt-2 rounded-xl bg-slate-50 border p-4">
          <div className="flex flex-wrap items-end gap-2 mb-3">
            <div className="font-semibold text-[#0F2942] mr-auto">Sheds ({f.sheds.length})</div>
            <Input className="w-32 h-9" type="number" min="1" placeholder="No. sheds" value={count} onChange={(e) => setCount(e.target.value)} data-testid="farm-shed-count-input" />
            <Button variant="outline" size="sm" onClick={makeSheds} data-testid="farm-shed-generate-btn">Set sheds</Button>
            <Button variant="outline" size="sm" onClick={() => setF({ ...f, sheds: [...f.sheds, { label: String(f.sheds.length + 1), area_m2: "" }] })} data-testid="farm-add-shed-btn"><Plus size={14} /> Add</Button>
          </div>
          <div className="grid sm:grid-cols-2 gap-2">
            {f.sheds.map((s, i) => (
              <div key={i} className="flex items-center gap-2 bg-white border rounded-lg p-2">
                <span className="text-xs text-slate-400 w-10">Shed</span>
                <Input className="h-9 w-20" value={s.label} onChange={(e) => setShed(i, "label", e.target.value)} data-testid={`farm-shed-label-${i}`} />
                <Input className="h-9" type="number" placeholder="Area m²" value={s.area_m2 ?? ""} onChange={(e) => setShed(i, "area_m2", e.target.value)} data-testid={`farm-shed-area-${i}`} />
                <button className="text-slate-400 hover:text-red-600 p-1" onClick={() => setF({ ...f, sheds: f.sheds.filter((_, j) => j !== i) })} data-testid={`farm-shed-remove-${i}`}><Trash2 size={16} /></button>
              </div>
            ))}
          </div>
        </div>
        <Button onClick={save} disabled={!f.name} className="rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E]" data-testid="farm-save-btn">Save farm</Button>
      </DialogContent>
    </Dialog>
  );
};
