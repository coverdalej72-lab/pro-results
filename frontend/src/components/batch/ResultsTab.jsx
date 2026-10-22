import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { fmt, fmtInt } from "../../lib/api";
import { StatCard } from "../StatCard";
import { OverlayCharts } from "../OverlayCharts";
import { SettlementCard } from "./SettlementCard";
import { Fold } from "./Fold";

const diffCls = (v) => (v == null ? "" : v >= 0 ? "text-emerald-700" : "text-red-600");

const ChartBox = ({ title, children, testId }) => (
  <div className="rounded-2xl border bg-white p-5" data-testid={testId}>
    <div className="font-display font-bold text-lg text-[#0F2942] mb-3">{title}</div>
    <div className="h-64">{children}</div>
  </div>
);

export const ResultsTab = ({ data, sheds: shedsNode = null, ranking = null, feed = null }) => {
  const { totals: t, sheds, farm, mortality_series } = data;
  const baiada = farm.integrator === "baiada";
  const main = baiada
    ? [["CFCR", fmt(t.cfcr, 3), `std ${t.std_weight}kg`], ["FCR", fmt(t.fcr, 3), "feed ÷ kg caught"]]
    : [["FCR", fmt(t.fcr, 3), "feed ÷ kg caught"], ["CFCR", fmt(t.cfcr, 3), `std ${t.std_weight}kg`]];
  const shedChart = sheds.map((s) => ({ shed: `Shed ${s.label}`, Actual: s.avg_weight, Estimate: s.avg_estimate }));

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-8 gap-3">
        <StatCard tone="navy" label={main[0][0]} value={main[0][1]} sub={main[0][2]} testId="result-main-1" />
        <StatCard tone="gold" label={main[1][0]} value={main[1][1]} sub={main[1][2]} testId="result-main-2" delay={50} />
        <StatCard label="cAge" value={fmt(t.cage, 2)} sub={`correct age to ${t.std_weight} · avg age ${fmt(t.avg_age, 2)}`} testId="result-cage" delay={100} />
        <StatCard label="Avg weight" value={`${fmt(t.avg_weight, 3)}`} sub={t.est_diff != null ? `${t.est_diff >= 0 ? "+" : ""}${fmt(t.est_diff, 3)} vs estimate` : "kg per bird"} testId="result-avg-weight" delay={150} />
        <StatCard label="Liveability" value={`${fmt(t.liveability_pct, 2)}%`} sub={`${fmtInt(t.morts)} morts (${fmt(t.mortality_pct, 2)}%)`} testId="result-liveability" delay={200} />
        <StatCard label="Total kg" value={fmtInt(Math.round(t.total_kg))} sub={`${fmtInt(t.caught)} birds caught`} testId="result-total-kg" delay={250} />
        <StatCard label="Feed used" value={fmtInt(Math.round(t.feed_used))} sub={`${fmtInt(t.feed_delivered)} in − ${fmtInt(t.closing_feed_kg)} left`} testId="result-feed-used" delay={300} />
        <StatCard label="EPEF / gain" value={fmt(t.epef, 0)} sub={`${fmt(t.daily_gain_g, 1)} g/day${t.kg_per_m2 ? ` · ${fmt(t.kg_per_m2, 1)} kg/m²` : ""}`} testId="result-epef" delay={350} />
      </div>

      <div className="grid xl:grid-cols-[1fr_380px] gap-6 items-start">
        <div>{shedsNode}</div>
        <div data-testid="overview-settlement">
          <Fold id="settlement" title="Settlement summary"><SettlementCard data={data} /></Fold>
        </div>
      </div>

      <Fold id="ranking" title="Shed ranking & charts">
      <div className="grid xl:grid-cols-2 gap-6 items-start">
        <div>{ranking}</div>
        <div className="grid md:grid-cols-2 gap-4">
          <ChartBox title="Avg weight by shed" testId="chart-shed-weights">
          <ResponsiveContainer>
            <BarChart data={shedChart}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="shed" fontSize={10} />
              <YAxis fontSize={11} domain={[0, "auto"]} />
              <Tooltip />
              <Legend />
              <Bar dataKey="Actual" fill="#0F2942" radius={[6, 6, 0, 0]} />
              <Bar dataKey="Estimate" fill="#D4AF37" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
          </ChartBox>
          <ChartBox title="Cumulative mortality %" testId="chart-mortality">
          {mortality_series.length ? (
            <ResponsiveContainer>
              <LineChart data={mortality_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" fontSize={10} />
                <YAxis fontSize={11} />
                <Tooltip />
                <Line type="monotone" dataKey="cum_pct" name="Cum. mort %" stroke="#DC2626" strokeWidth={2.5} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full grid place-items-center text-sm text-slate-400">Log daily morts to see the trend</div>
          )}
          </ChartBox>
        </div>
      </div>
      </Fold>

      <div className="grid 2xl:grid-cols-2 gap-6 items-start">
      <Fold id="shed-table" title="Shed table">
      <div className="overflow-x-auto rounded-2xl border bg-white">
        <table className="w-full text-xs" data-testid="results-shed-table">
          <thead className="bg-slate-50 text-[11px] uppercase tracking-wider text-slate-500">
            <tr>{["Shed", "Placed", "Morts", "Caught", "Left", "Total kg", "Avg wt", "Est.", "Diff", "Avg age", "Liv %", "kg/m²"].map((h) => <th key={h} className="px-3 py-2 text-left whitespace-nowrap">{h}</th>)}</tr>
          </thead>
          <tbody>
            {sheds.map((s) => (
              <tr key={s.label} className="border-t" data-testid={`results-shed-row-${s.label}`}>
                <td className="px-3 py-2 font-bold text-[#0F2942]">{s.label}</td>
                <td className="px-3 py-2 font-num">{fmtInt(s.placed)}</td>
                <td className="px-3 py-2 font-num">{fmtInt(s.morts)}</td>
                <td className="px-3 py-2 font-num">{fmtInt(s.caught)}</td>
                <td className="px-3 py-2 font-num">{fmtInt(s.remaining)}</td>
                <td className="px-3 py-2 font-num">{fmtInt(Math.round(s.total_kg))}</td>
                <td className="px-3 py-2 font-num font-bold">{fmt(s.avg_weight, 3)}</td>
                <td className="px-3 py-2 font-num">{fmt(s.avg_estimate, 2)}</td>
                <td className={`px-4 py-3 font-num ${diffCls(s.est_diff)}`}>{s.est_diff != null ? `${s.est_diff >= 0 ? "+" : ""}${fmt(s.est_diff, 3)}` : "—"}</td>
                <td className="px-3 py-2 font-num">{fmt(s.avg_age, 1)}</td>
                <td className="px-3 py-2 font-num">{fmt(s.liveability_pct, 2)}</td>
                <td className="px-3 py-2 font-num">{fmt(s.kg_per_m2, 1)}</td>
              </tr>
            ))}
            <tr className="border-t-2 border-[#0F2942] bg-[#FEF3C7]/40 font-bold" data-testid="results-total-row">
              <td className="px-3 py-2">Farm</td>
              <td className="px-3 py-2 font-num">{fmtInt(t.placed)}</td>
              <td className="px-3 py-2 font-num">{fmtInt(t.morts)}</td>
              <td className="px-3 py-2 font-num">{fmtInt(t.caught)}</td>
              <td className="px-3 py-2 font-num">{fmtInt(t.remaining)}</td>
              <td className="px-3 py-2 font-num">{fmtInt(Math.round(t.total_kg))}</td>
              <td className="px-3 py-2 font-num">{fmt(t.avg_weight, 3)}</td>
              <td className="px-3 py-2 font-num">{fmt(t.avg_estimate, 2)}</td>
              <td className={`px-4 py-3 font-num ${diffCls(t.est_diff)}`}>{t.est_diff != null ? fmt(t.est_diff, 3) : "—"}</td>
              <td className="px-3 py-2 font-num">{fmt(t.avg_age, 1)}</td>
              <td className="px-3 py-2 font-num">{fmt(t.liveability_pct, 2)}</td>
              <td className="px-3 py-2 font-num">{fmt(t.kg_per_m2, 1)}</td>
            </tr>
          </tbody>
        </table>
      </div>
      </Fold>
        {feed && <div data-testid="overview-section-feed"><Fold id="feed" title="Feed">{feed}</Fold></div>}
      </div>

      <Fold id="overlay" title="This batch vs the last 12 months" sub="Gold line is this batch, overlaid on every batch on this farm placed in the last 12 months.">
        <OverlayCharts batchId={data.batch.id} />
      </Fold>
    </div>
  );
};
