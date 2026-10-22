import { Trophy, TriangleAlert } from "lucide-react";
import { fmt } from "../../lib/api";

const RankList = ({ title, rows, field, digits, unit, avg, testId }) => {
  const sorted = rows.filter((s) => s[field] != null).sort((a, b) => b[field] - a[field]);
  if (!sorted.length)
    return (
      <div className="rounded-2xl border bg-white p-5" data-testid={testId}>
        <div className="font-display font-bold text-lg text-[#0F2942]">{title}</div>
        <div className="text-sm text-slate-400 mt-2">Not enough data yet</div>
      </div>
    );
  const max = sorted[0][field];
  const min = sorted[sorted.length - 1][field];
  const span = max - min || 1;
  return (
    <div className="rounded-2xl border bg-white p-5" data-testid={testId}>
      <div className="flex items-baseline justify-between mb-3">
        <div className="font-display font-bold text-lg text-[#0F2942]">{title}</div>
        <div className="text-xs text-slate-500">Farm avg <b className="font-num text-slate-800">{fmt(avg, digits)}{unit}</b></div>
      </div>
      <div className="space-y-1.5">
        {sorted.map((s, i) => {
          const best = i === 0 && sorted.length > 1;
          const worst = i === sorted.length - 1 && sorted.length > 1;
          const diff = avg != null ? s[field] - avg : null;
          return (
            <div key={s.label} className={`flex items-center gap-3 rounded-lg px-2 py-1.5 ${best ? "bg-[#FEF3C7]" : worst ? "bg-red-50" : ""}`} data-testid={`${testId}-row-${s.label}`}>
              <span className="w-5 text-xs font-bold text-slate-400 font-num">{i + 1}</span>
              <span className="w-16 text-sm font-bold text-[#0F2942] whitespace-nowrap flex-1 sm:flex-none">Shed {s.label}</span>
              <div className="hidden sm:block flex-1 h-2.5 rounded-full bg-slate-100 overflow-hidden">
                <div className={`h-full rounded-full ${best ? "bg-[#D4AF37]" : worst ? "bg-red-500" : "bg-[#0F2942]"}`} style={{ width: `${25 + ((s[field] - min) / span) * 75}%` }} />
              </div>
              <span className="w-16 text-right font-num text-sm font-bold">{fmt(s[field], digits)}{unit}</span>
              <span className={`w-14 text-right font-num text-xs ${diff == null ? "" : diff >= 0 ? "text-emerald-700" : "text-red-600"}`}>
                {diff == null ? "" : `${diff >= 0 ? "+" : ""}${fmt(diff, digits)}`}
              </span>
              <span className="w-4">{best ? <Trophy size={14} className="text-[#B8860B]" /> : worst ? <TriangleAlert size={14} className="text-red-500" /> : null}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const ShedRanking = ({ data, stacked = false }) => {
  const { sheds, totals } = data;
  const weighed = sheds.filter((s) => s.caught > 0);
  const placed = sheds.filter((s) => s.placed > 0);
  return (
    <div data-testid="shed-ranking">
      <h3 className="font-display text-xl font-bold text-[#0F2942] mb-3">Shed ranking</h3>
      <div className={`grid gap-4 ${stacked ? "lg:grid-cols-2 xl:grid-cols-1" : "lg:grid-cols-2"}`}>
        <RankList title="Average weight (kg)" rows={weighed} field="avg_weight" digits={3} unit="" avg={totals.avg_weight} testId="ranking-weight" />
        <RankList title="Liveability" rows={placed} field="liveability_pct" digits={2} unit="%" avg={totals.liveability_pct} testId="ranking-liveability" />
      </div>
    </div>
  );
};
