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

  return (
    <div className="overflow-x-auto rounded-2xl border bg-white">
      <table className="w-full text-sm" data-testid="catches-table">
        <thead className="bg-[#0F2942] text-white text-[11px] uppercase tracking-wider">
          <tr>{["Date", "Grower", "Shed", "Age", "Birds", "Estimate", "Actual", "Total kg", ""].map((h) => <th key={h} className="px-4 py-3 text-left">{h}</th>)}</tr>
        </thead>
        <tbody>
          {data.catches.map((c) => (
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
};
