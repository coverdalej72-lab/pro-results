import { Link } from "react-router-dom";
import { fmt, fmtInt, INTEGRATORS } from "../lib/api";

export const headline = (integrator, t) =>
  integrator === "baiada"
    ? [["CFCR", fmt(t.cfcr, 3)], ["FCR", fmt(t.fcr, 3)]]
    : [["FCR", fmt(t.fcr, 3)], ["CFCR", fmt(t.cfcr, 3)]];

export const BatchCard = ({ b, i = 0 }) => {
  const t = b.totals;
  const [[k1, v1], [k2, v2]] = headline(b.integrator, t);
  return (
    <Link
      to={`/batches/${b.id}`}
      className="lift rise block rounded-2xl border border-slate-200 bg-white p-5"
      style={{ animationDelay: `${i * 60}ms` }}
      data-testid={`batch-card-${b.id}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">{b.farm_name} · {INTEGRATORS[b.integrator] || "—"}</div>
          <div className="font-display text-xl font-bold text-[#0F2942] mt-0.5">{b.name}</div>
          <div className="text-xs text-slate-500">Placed {b.placement_date}</div>
        </div>
        <span className={`text-[10px] font-bold uppercase px-2.5 py-1 rounded-full ${b.status === "active" ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-500"}`}>
          {b.status}
        </span>
      </div>
      <div className="grid grid-cols-4 gap-2 mt-5">
        <div className="col-span-2 rounded-xl bg-[#0F2942] text-white p-3">
          <div className="text-[10px] uppercase tracking-wider text-[#D4AF37] font-bold">{k1}</div>
          <div className="font-num text-2xl font-bold">{v1}</div>
        </div>
        <div className="rounded-xl bg-slate-50 p-3">
          <div className="text-[10px] uppercase tracking-wider text-slate-500 font-bold">{k2}</div>
          <div className="font-num text-lg font-bold">{v2}</div>
        </div>
        <div className="rounded-xl bg-[#FEF3C7] p-3">
          <div className="text-[10px] uppercase tracking-wider text-slate-600 font-bold">cAge</div>
          <div className="font-num text-lg font-bold">{fmt(t.cage, 1)}</div>
        </div>
      </div>
      <div className="grid grid-cols-3 gap-2 mt-3 text-xs text-slate-500">
        <div>Avg wt <b className="font-num text-slate-800">{fmt(t.avg_weight, 3)}</b></div>
        <div>Liv. <b className="font-num text-slate-800">{fmt(t.liveability_pct, 1)}%</b></div>
        <div>Caught <b className="font-num text-slate-800">{fmtInt(t.caught)}</b></div>
      </div>
    </Link>
  );
};
