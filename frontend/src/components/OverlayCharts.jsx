import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../lib/api";

const SHADES = ["#0F2942", "#0369A1", "#059669", "#7C3AED", "#DC2626", "#475569", "#0891B2", "#65A30D", "#B45309", "#BE185D", "#1D4ED8", "#334155"];

const merge = (rows, key, val) => {
  const map = {};
  rows.forEach((r) => r[key].forEach((p) => {
    map[p.age] = map[p.age] || { age: p.age };
    map[p.age][r.id] = p[val];
  }));
  return Object.values(map).sort((a, b) => a.age - b.age);
};

const Box = ({ title, sub, children, testId, empty }) => (
  <div className="rounded-2xl border bg-white p-5 rise" data-testid={testId}>
    <div className="font-display font-bold text-lg text-[#0F2942]">{title}</div>
    {sub && <div className="text-xs text-slate-500 mb-3">{sub}</div>}
    <div className="h-72">{empty ? <div className="h-full grid place-items-center text-sm text-slate-400 text-center px-4">{empty}</div> : <ResponsiveContainer>{children}</ResponsiveContainer>}</div>
  </div>
);

const lines = (rows, key) => rows.map((r, i) => ({ r, i })).filter(({ r }) => !key || r[key].length).map(({ r, i }) => (
  <Line key={r.id} type="monotone" dataKey={r.id} name={r.is_current ? `${r.name} (this batch)` : r.name} connectNulls dot={false}
    stroke={r.is_current ? "#B8860B" : SHADES[i % SHADES.length]} strokeWidth={r.is_current ? 4 : 1.6} strokeOpacity={r.is_current ? 1 : 0.7} />
));

export const OverlayCharts = ({ batchId }) => {
  const [rows, setRows] = useState(null);
  useEffect(() => {
    api.get("/analytics/overlay", { params: batchId ? { batch_id: batchId } : {} }).then((r) => setRows(r.data)).catch(() => setRows([]));
  }, [batchId]);
  if (!rows) return null;
  if (!rows.length) return <div className="text-sm text-slate-400" data-testid="overlay-empty">No batches in the last 12 months yet.</div>;

  const mort = merge(rows, "mort", "pct");
  const weight = merge(rows, "weight", "w");
  const results = rows.map((r) => ({ name: r.name, current: r.is_current, FCR: r.totals.fcr, CFCR: r.totals.cfcr, "Avg wt": r.totals.avg_weight || null, Liveability: r.totals.caught ? r.totals.liveability_pct : null }));
  const sub = `${rows.length} batch${rows.length === 1 ? "" : "es"} placed in the last 12 months`;

  return (
    <div className="grid md:grid-cols-2 2xl:grid-cols-4 gap-4" data-testid="overlay-charts">
      <Box title="Cumulative mortality % by age" sub={sub} testId="overlay-mortality" empty={mort.length ? null : "Import MTech flock cards or log morts to see mortality by age"}>
        <LineChart data={mort}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="age" fontSize={11} label={{ value: "Age (days)", position: "insideBottom", offset: -2, fontSize: 11 }} />
          <YAxis fontSize={12} />
          <Tooltip labelFormatter={(a) => `Day ${a}`} />
          <Legend wrapperStyle={{ fontSize: 11 }} />
          {lines(rows, "mort")}
        </LineChart>
      </Box>      <Box title="Bird weight by age (kg)" sub="From MTech weigh days" testId="overlay-weight" empty={weight.length ? null : "Import MTech flock cards to see weights"}>
          <LineChart data={weight}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="age" fontSize={11} />
            <YAxis fontSize={12} domain={[0, "auto"]} />
            <Tooltip labelFormatter={(a) => `Day ${a}`} />
            <Legend wrapperStyle={{ fontSize: 11 }} />
            {lines(rows, "weight")}
          </LineChart>
      </Box>
      <Box title="FCR & CFCR by batch" sub={sub} testId="overlay-fcr" empty={results.some((r) => r.FCR != null) ? null : "Add feed and catches to see FCR"}>
        <BarChart data={results}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="name" fontSize={11} />
          <YAxis fontSize={12} domain={[0, "auto"]} />
          <Tooltip />
          <Legend />
          <Bar dataKey="FCR" fill="#D4AF37" radius={[6, 6, 0, 0]} />
          <Bar dataKey="CFCR" fill="#0F2942" radius={[6, 6, 0, 0]} />
        </BarChart>
      </Box>
      <Box title="Avg weight & liveability by batch" sub={sub} testId="overlay-weight-liv">
        <LineChart data={results}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="name" fontSize={11} />
          <YAxis yAxisId="w" fontSize={12} domain={[0, "auto"]} />
          <YAxis yAxisId="l" orientation="right" fontSize={12} domain={["auto", 100]} />
          <Tooltip />
          <Legend />
          <Line yAxisId="w" type="monotone" dataKey="Avg wt" stroke="#0F2942" strokeWidth={2.5} />
          <Line yAxisId="l" type="monotone" dataKey="Liveability" stroke="#059669" strokeWidth={2.5} />
        </LineChart>
      </Box>
    </div>
  );
};
