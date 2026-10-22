import { useEffect, useState } from "react";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";
import { api, fmt } from "../lib/api";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./ui/select";

// [key, label, digits, better: "low" | "high" | null, suffix]
const METRICS = [
  ["placed", "Birds placed", 0, null, ""],
  ["caught", "Birds settled", 0, null, ""],
  ["total_kg", "Kg settled", 0, "high", ""],
  ["avg_weight", "Ave L/WT", 3, "high", ""],
  ["avg_age", "Ave age (days)", 2, null, ""],
  ["cage", "Correct age to 2.45", 2, "low", ""],
  ["settled_morts", "Mortality birds", 0, "low", ""],
  ["settled_morts_pct", "Mortality %", 2, "low", "%"],
  ["morts7_pct", "7 day mort %", 3, "low", "%"],
  ["card_morts", "Total cards morts", 0, "low", ""],
  ["variance_pct", "Variance %", 3, "low", "%"],
  ["feed_used", "Feed kilos used", 0, null, ""],
  ["fcr", "Feed conversion", 3, "low", ""],
  ["cfcr", "CFCR to 2.45", 3, "low", ""],
  ["liveability_pct", "Liveability %", 2, "high", "%"],
];

const Delta = ({ a, b, digits, better, suffix }) => {
  if (a == null || b == null) return <span className="text-slate-300">—</span>;
  const d = b - a;
  const zero = Math.abs(d) < Math.pow(10, -digits) / 2;
  const good = better === "high" ? d > 0 : better === "low" ? d < 0 : null;
  const cls = zero || good === null ? "text-slate-500" : good ? "text-emerald-700 bg-emerald-50" : "text-red-600 bg-red-50";
  const Icon = zero ? Minus : d > 0 ? ArrowUpRight : ArrowDownRight;
  return (
    <span className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 font-num text-xs font-bold ${cls}`}>
      <Icon size={12} />{d > 0 ? "+" : ""}{fmt(d, digits)}{suffix}
      {!zero && good !== null && <span className="font-sans font-semibold">{good ? "better" : "worse"}</span>}
    </span>
  );
};

const Picker = ({ value, onChange, batches, exclude, testId }) => (
  <Select value={value || ""} onValueChange={onChange}>
    <SelectTrigger className="h-11 rounded-full bg-white" data-testid={testId}><SelectValue placeholder="Choose batch" /></SelectTrigger>
    <SelectContent>
      {batches.filter((b) => b.id !== exclude).map((b) => <SelectItem key={b.id} value={b.id}>{b.farm_name} · {b.name} ({b.placement_date})</SelectItem>)}
    </SelectContent>
  </Select>
);

export const BatchCompare = () => {
  const [batches, setBatches] = useState([]);
  const [aId, setAId] = useState(null);
  const [bId, setBId] = useState(null);
  const [res, setRes] = useState({});

  useEffect(() => {
    api.get("/batches").then((r) => {
      const list = [...r.data].sort((x, y) => (x.placement_date < y.placement_date ? 1 : -1));
      setBatches(list);
      const closed = list.filter((b) => b.status !== "active");
      const pair = closed.length >= 2 ? closed : list;
      if (pair.length >= 2) {
        setBId(pair[0].id);
        setAId(pair[1].id);
      }
    });
  }, []);

  useEffect(() => {
    [aId, bId].filter((id) => id && !res[id]).forEach((id) => {
      api.get(`/batches/${id}/results`).then((r) => setRes((p) => ({ ...p, [id]: r.data.totals })));
    });
  }, [aId, bId, res]);

  if (batches.length < 2)
    return (
      <div className="rounded-2xl border-2 border-dashed bg-white p-6 text-sm text-slate-500" data-testid="compare-empty">
        Add at least two batches (or past results from Batches → Add past result) to compare them side by side.
      </div>
    );

  const A = res[aId];
  const B = res[bId];
  const nameOf = (id) => batches.find((b) => b.id === id)?.name || "";
  const scored = METRICS.filter((m) => m[3] && A && B && A[m[0]] != null && B[m[0]] != null);
  const better = scored.filter(([k, , d, dir]) => {
    const diff = B[k] - A[k];
    return Math.abs(diff) >= Math.pow(10, -d) / 2 && (dir === "high" ? diff > 0 : diff < 0);
  }).length;

  return (
    <div className="rounded-2xl border bg-white overflow-hidden rise" data-testid="batch-compare">
      <div className="p-5 grid sm:grid-cols-2 gap-3 bg-slate-50 border-b">
        <div><div className="text-[10px] font-bold uppercase tracking-wider text-slate-500 mb-1">Batch A</div><Picker value={aId} onChange={setAId} batches={batches} exclude={bId} testId="compare-batch-a" /></div>
        <div><div className="text-[10px] font-bold uppercase tracking-wider text-[#B8860B] mb-1">Batch B (compared with A)</div><Picker value={bId} onChange={setBId} batches={batches} exclude={aId} testId="compare-batch-b" /></div>
      </div>
      {A && B && (
        <>
          <div className="px-5 py-3 text-sm text-[#0F2942] font-semibold" data-testid="compare-summary">
            {nameOf(bId)} was better on <span className="text-emerald-700">{better}</span> of {scored.length} measures vs {nameOf(aId)}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm" data-testid="compare-table">
              <thead className="bg-[#0F2942] text-white text-[11px] uppercase tracking-wider">
                <tr>
                  <th className="px-4 py-3 text-left sticky left-0 bg-[#0F2942]">Measure</th>
                  <th className="px-4 py-3 text-right whitespace-nowrap">{nameOf(aId)}</th>
                  <th className="px-4 py-3 text-right whitespace-nowrap text-[#D4AF37]">{nameOf(bId)}</th>
                  <th className="px-4 py-3 text-right">Change</th>
                </tr>
              </thead>
              <tbody>
                {METRICS.map(([k, l, d, dir, s]) => (
                  <tr key={k} className="border-t" data-testid={`compare-row-${k}`}>
                    <td className="px-4 py-2.5 text-slate-600 whitespace-nowrap sticky left-0 bg-white">{l}</td>
                    <td className="px-4 py-2.5 text-right font-num">{A[k] != null ? `${fmt(A[k], d)}${s}` : "—"}</td>
                    <td className="px-4 py-2.5 text-right font-num font-bold">{B[k] != null ? `${fmt(B[k], d)}${s}` : "—"}</td>
                    <td className="px-4 py-2.5 text-right whitespace-nowrap"><Delta a={A[k]} b={B[k]} digits={d} better={dir} suffix={s} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
};
