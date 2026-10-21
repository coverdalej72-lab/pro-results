import { useEffect, useState } from "react";
import { toast } from "sonner";
import { api, errMsg, today } from "../lib/api";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "./ui/dialog";
import { Input } from "./ui/input";
import { Label } from "./ui/label";
import { Button } from "./ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./ui/select";

export const BatchDialog = ({ open, onOpenChange, farms, batch, defaultFarmId, onSaved }) => {
  const [b, setB] = useState(null);

  useEffect(() => {
    if (!open) return;
    if (batch) {
      const farm = farms.find((x) => x.id === batch.farm_id);
      const have = new Set(batch.sheds.map((s) => String(s.label)));
      const extra = (farm?.sheds || []).filter((s) => !have.has(String(s.label))).map((s) => ({ label: s.label, birds_placed: "" }));
      setB({ ...batch, sheds: [...batch.sheds, ...extra] });
    } else {
      const farm = farms.find((x) => x.id === defaultFarmId) || farms[0];
      setB({
        farm_id: farm?.id || "",
        name: "",
        placement_date: today(),
        sheds: (farm?.sheds || []).map((s) => ({ label: s.label, birds_placed: "" })),
        closing_feed_kg: 0,
        status: "active",
        notes: "",
      });
    }
  }, [open, batch, farms, defaultFarmId]);

  if (!b) return null;
  const pickFarm = (id) => {
    const farm = farms.find((x) => x.id === id);
    setB({ ...b, farm_id: id, sheds: farm.sheds.map((s) => ({ label: s.label, birds_placed: "" })) });
  };
  const setBirds = (i, v) => setB({ ...b, sheds: b.sheds.map((s, j) => (j === i ? { ...s, birds_placed: v } : s)) });
  const total = b.sheds.reduce((a, s) => a + (parseInt(s.birds_placed, 10) || 0), 0);

  const save = async () => {
    const body = { ...b, closing_feed_kg: parseFloat(b.closing_feed_kg) || 0, sheds: b.sheds.map((s) => ({ label: s.label, birds_placed: parseInt(s.birds_placed, 10) || 0, done: !!s.done, inventory: s.inventory ?? null })) };
    try {
      const r = batch ? await api.put(`/batches/${batch.id}`, body) : await api.post("/batches", body);
      toast.success("Batch saved");
      onOpenChange(false);
      onSaved(r.data);
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto" data-testid="batch-dialog">
        <DialogHeader><DialogTitle className="font-display text-2xl">{batch ? "Edit batch" : "New batch / placement"}</DialogTitle></DialogHeader>
        <div className="grid sm:grid-cols-2 gap-4">
          <div>
            <Label>Farm</Label>
            <Select value={b.farm_id} onValueChange={pickFarm} disabled={!!batch}>
              <SelectTrigger data-testid="batch-farm-select"><SelectValue placeholder="Choose farm" /></SelectTrigger>
              <SelectContent>
                {farms.map((f) => <SelectItem key={f.id} value={f.id}>{f.name}</SelectItem>)}
              </SelectContent>
            </Select>
          </div>
          <div><Label>Batch name / number</Label><Input value={b.name} placeholder="e.g. Batch 12" onChange={(e) => setB({ ...b, name: e.target.value })} data-testid="batch-name-input" /></div>
          <div><Label>Placement date</Label><Input type="date" value={b.placement_date} onChange={(e) => setB({ ...b, placement_date: e.target.value })} data-testid="batch-placement-input" /></div>
          <div>
            <Label>Status</Label>
            <Select value={b.status} onValueChange={(v) => setB({ ...b, status: v })}>
              <SelectTrigger data-testid="batch-status-select"><SelectValue /></SelectTrigger>
              <SelectContent>
                <SelectItem value="active">Active</SelectItem>
                <SelectItem value="closed">Closed (all caught)</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div><Label>Feed left in silos at end (kg)</Label><Input type="number" value={b.closing_feed_kg} onChange={(e) => setB({ ...b, closing_feed_kg: e.target.value })} data-testid="batch-closing-feed-input" /></div>
        </div>
        <div className="rounded-xl bg-slate-50 border p-4">
          <div className="flex justify-between mb-3">
            <span className="font-semibold text-[#0F2942]">Birds placed per shed</span>
            <span className="font-num text-sm text-slate-600" data-testid="batch-total-placed">{total.toLocaleString()} birds</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2">
            {b.sheds.map((s, i) => (
              <div key={s.label + i} className="flex items-center gap-2 bg-white border rounded-lg px-3 py-2">
                <span className="text-sm font-semibold text-slate-500 w-16">Shed {s.label}</span>
                <Input className="h-9" type="number" value={s.birds_placed} onChange={(e) => setBirds(i, e.target.value)} data-testid={`batch-shed-birds-${s.label}`} />
              </div>
            ))}
          </div>
        </div>
        <Button onClick={save} disabled={!b.farm_id || !b.name} className="rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E]" data-testid="batch-save-btn">Save batch</Button>
      </DialogContent>
    </Dialog>
  );
};
