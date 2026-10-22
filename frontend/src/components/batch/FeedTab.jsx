import { useState } from "react";
import { toast } from "sonner";
import { Trash2 } from "lucide-react";
import { api, errMsg, fmtInt, today } from "../../lib/api";
import { Input } from "../ui/input";
import { Label } from "../ui/label";
import { Button } from "../ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../ui/select";

const TYPES = ["Starter", "Grower", "Finisher", "Withdrawal"];

export const FeedTab = ({ data, onChange }) => {
  const { batch, feeds, totals } = data;
  const [f, setF] = useState({ date: today(), feed_type: "Starter", kg: "" });

  const add = async () => {
    try {
      await api.post(`/batches/${batch.id}/feed`, { ...f, kg: parseFloat(f.kg) });
      setF({ ...f, kg: "" });
      onChange();
    } catch (e) {
      toast.error(errMsg(e));
    }
  };
  const remove = async (id) => {
    await api.delete(`/batches/${batch.id}/feed/${id}`);
    onChange();
  };
  const byType = TYPES.map((t) => [t, feeds.filter((x) => x.feed_type === t).reduce((a, x) => a + x.kg, 0)]);

  return (
    <div className="grid lg:grid-cols-5 gap-6">
      <div className="lg:col-span-3 space-y-4">
        <div className="rounded-2xl border bg-white p-5 grid sm:grid-cols-2 xl:grid-cols-4 2xl:grid-cols-2 gap-3 items-end">
          <div><Label>Date</Label><Input type="date" value={f.date} onChange={(e) => setF({ ...f, date: e.target.value })} data-testid="feed-date-input" /></div>
          <div>
            <Label>Type</Label>
            <Select value={f.feed_type} onValueChange={(v) => setF({ ...f, feed_type: v })}>
              <SelectTrigger data-testid="feed-type-select"><SelectValue /></SelectTrigger>
              <SelectContent>{TYPES.map((t) => <SelectItem key={t} value={t}>{t}</SelectItem>)}</SelectContent>
            </Select>
          </div>
          <div><Label>Kg delivered</Label><Input type="number" value={f.kg} onChange={(e) => setF({ ...f, kg: e.target.value })} data-testid="feed-kg-input" /></div>
          <Button onClick={add} disabled={!f.kg} className="rounded-full h-10 bg-[#0F2942] hover:bg-[#173A5E]" data-testid="feed-add-btn">Add delivery</Button>
        </div>
        <div className="rounded-2xl border bg-white overflow-auto max-h-[420px]">
          <table className="w-full text-sm" data-testid="feed-table">
            <thead className="bg-slate-50 text-[11px] uppercase tracking-wider text-slate-500 sticky top-0">
              <tr><th className="px-4 py-3 text-left">Date</th><th className="px-4 py-3 text-left">Type</th><th className="px-4 py-3 text-right">Kg</th><th /></tr>
            </thead>
            <tbody>
              {feeds.length === 0 && <tr><td colSpan={4} className="px-4 py-6 text-slate-400" data-testid="feed-empty">No deliveries yet.</td></tr>}
              {feeds.map((x) => (
                <tr key={x.id} className="border-t" data-testid={`feed-row-${x.id}`}>
                  <td className="px-4 py-3">{x.date}</td>
                  <td className="px-4 py-3">{x.feed_type}</td>
                  <td className="px-4 py-3 text-right font-num">{fmtInt(x.kg)}</td>
                  <td className="px-2"><button onClick={() => remove(x.id)} className="p-2 text-slate-400 hover:text-red-600" data-testid={`feed-delete-${x.id}`}><Trash2 size={14} /></button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <div className="lg:col-span-2 rounded-2xl bg-[#0F2942] text-white p-6 h-fit">
        <div className="text-[11px] uppercase tracking-wider text-[#D4AF37] font-bold">Feed summary</div>
        <div className="space-y-2 mt-4">
          {byType.map(([t, kg]) => (
            <div key={t} className="flex justify-between text-sm"><span className="text-slate-300">{t}</span><span className="font-num">{fmtInt(kg)} kg</span></div>
          ))}
          <div className="border-t border-white/20 pt-2 flex justify-between"><span>Delivered</span><span className="font-num font-bold" data-testid="feed-total-delivered">{fmtInt(totals.feed_delivered)} kg</span></div>
          <div className="flex justify-between text-sm"><span className="text-slate-300">Left in silos</span><span className="font-num">{totals.closing_feed_kg ? `−${fmtInt(totals.closing_feed_kg)}` : "0"} kg</span></div>
          <div className="flex justify-between text-lg"><span className="text-[#D4AF37]">Feed used</span><span className="font-num font-bold" data-testid="feed-total-used">{fmtInt(totals.feed_used)} kg</span></div>
        </div>
        <div className="text-xs text-slate-400 mt-4">Set feed left in silos at the end via Edit batch.</div>
      </div>
    </div>
  );
};
