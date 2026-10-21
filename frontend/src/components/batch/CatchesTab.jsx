import { toast } from "sonner";
import { Trash2, ClipboardPaste } from "lucide-react";
import { api, errMsg, fmt, fmtInt } from "../../lib/api";
import { Empty } from "../StatCard";
import { Button } from "../ui/button";

export const CatchesTab = ({ data, onChange, onAdd }) => {
  const remove = async (c) => {
    try {
      await api.delete(`/batches/${data.batch.id}/catches/${c.id}`);
      onChange();
    } catch (e) {
      toast.error(errMsg(e));
    }
  };

  if (!data.catches.length)
    return (
      <Empty testId="catches-empty" title="No catches yet" text="Copy the table from the weighbridge email and paste it in, or upload a screenshot.">
        <Button onClick={onAdd} className="rounded-full bg-[#D4AF37] text-[#0F2942] font-bold hover:bg-[#c29d2c]" data-testid="catches-empty-add-btn"><ClipboardPaste size={16} /> Paste catch</Button>
      </Empty>
    );

  const dates = [...new Set(data.catches.map((c) => c.date))].sort();
  return (
    <div className="space-y-4" data-testid="catches-by-date">
      {dates.map((d) => {
        const rows = data.catches.filter((c) => c.date === d);
        const birds = rows.reduce((a, c) => a + c.birds, 0);
        const kg = rows.reduce((a, c) => a + c.total_kg, 0);
        return (
    <div key={d} className="overflow-x-auto rounded-2xl border bg-white" data-testid={`catch-date-group-${d}`}>
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 bg-[#FEF3C7]/60 border-b">
        <div className="font-display font-bold text-lg text-[#0F2942]">{d}</div>
        <div className="text-xs text-slate-600 font-num">{rows.length} catch rows · {fmtInt(birds)} birds · {fmtInt(Math.round(kg))} kg · avg {fmt(birds ? kg / birds : null, 3)}</div>
      </div>
      <table className="w-full text-sm" data-testid="catches-table">
        <thead className="bg-[#0F2942] text-white text-[11px] uppercase tracking-wider">
          <tr>{["Date", "Grower", "Shed", "Age", "Birds", "Estimate", "Actual", "Total kg", ""].map((h) => <th key={h} className="px-4 py-3 text-left">{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((c) => (
            <tr key={c.id} className="border-t" data-testid={`catch-row-${c.id}`}>
              <td className="px-4 py-3 whitespace-nowrap">{c.date}</td>
              <td className="px-4 py-3">{c.grower}</td>
              <td className="px-4 py-3 font-bold">{c.shed}</td>
              <td className="px-4 py-3 font-num">{c.age ?? "—"}</td>
              <td className="px-4 py-3 font-num">{fmtInt(c.birds)}</td>
              <td className="px-4 py-3 font-num">{fmt(c.estimate, 2)}</td>
              <td className="px-4 py-3 font-num font-bold">{fmt(c.actual, 2)}</td>
              <td className="px-4 py-3 font-num">{fmtInt(c.total_kg)}</td>
              <td className="px-2"><button onClick={() => remove(c)} className="p-2 text-slate-400 hover:text-red-600" data-testid={`catch-delete-${c.id}`}><Trash2 size={15} /></button></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
        );
      })}
    </div>
  );
};
