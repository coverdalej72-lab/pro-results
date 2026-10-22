import { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api, fmt } from "../lib/api";
import { PageHeader, StatCard, Empty } from "../components/StatCard";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";
import { BatchCompare } from "../components/BatchCompare";

const Chart = ({ title, children, testId }) => (
  <div className="rounded-2xl border bg-white p-5 rise" data-testid={testId}>
    <div className="font-display font-bold text-lg text-[#0F2942] mb-3">{title}</div>
    <div className="h-72">
      <ResponsiveContainer>{children}</ResponsiveContainer>
    </div>
  </div>
);

const avg = (arr, k) => {
  const v = arr.map((x) => x[k]).filter((x) => x != null);
  return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null;
};

export default function Analytics() {
  const [farms, setFarms] = useState([]);
  const [farmId, setFarmId] = useState("all");
  const [rows, setRows] = useState([]);

  useEffect(() => {
    api.get("/farms").then((r) => setFarms(r.data));
  }, []);
  useEffect(() => {
    api.get("/analytics/history", { params: farmId === "all" ? {} : { farm_id: farmId } }).then((r) => setRows(r.data));
  }, [farmId]);

  const data = rows.map((r) => ({ ...r, label: farmId === "all" ? `${r.farm_name} ${r.name}` : r.name }));
  const withFcr = data.filter((r) => r.fcr != null);
  const best = withFcr.length ? withFcr.reduce((a, b) => ((a.cfcr ?? a.fcr) < (b.cfcr ?? b.fcr) ? a : b)) : null;

  return (
    <div>
      <PageHeader eyebrow="Performance" title="Batch analytics">
        <Select value={farmId} onValueChange={setFarmId}>
          <SelectTrigger className="w-48 h-11 rounded-full bg-white" data-testid="analytics-farm-filter"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All farms</SelectItem>
            {farms.map((f) => <SelectItem key={f.id} value={f.id}>{f.name}</SelectItem>)}
          </SelectContent>
        </Select>
      </PageHeader>
      <div className="mb-10">
        <h2 className="font-display text-2xl font-bold text-[#0F2942] mb-1">Batch vs batch</h2>
        <p className="text-sm text-slate-500 mb-4">Pick two batches to see which numbers improved and by how much.</p>
        <BatchCompare />
      </div>
      {data.length === 0 ? (
        <Empty testId="analytics-empty" title="No batch history yet" text="Once you have batches with catches and feed, you will see FCR, CFCR, cAge and weight trends here." />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard tone="navy" label="Avg CFCR" value={fmt(avg(data, "cfcr"), 3)} sub={`${data.length} batches`} testId="analytics-avg-cfcr" />
            <StatCard tone="gold" label="Avg FCR" value={fmt(avg(data, "fcr"), 3)} testId="analytics-avg-fcr" delay={60} />
            <StatCard label="Avg cAge" value={fmt(avg(data, "cage"), 1)} sub="days" testId="analytics-avg-cage" delay={120} />
            <StatCard label="Best batch" value={best ? fmt(best.cfcr ?? best.fcr, 3) : "—"} sub={best ? best.label : "—"} testId="analytics-best" delay={180} />
          </div>
          <div className="grid lg:grid-cols-2 gap-4">
            <Chart title="FCR & CFCR by batch" testId="chart-fcr-history">
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" fontSize={11} />
                <YAxis fontSize={12} domain={["auto", "auto"]} />
                <Tooltip />
                <Legend />
                <Line type="monotone" dataKey="fcr" name="FCR" stroke="#D4AF37" strokeWidth={2.5} />
                <Line type="monotone" dataKey="cfcr" name="CFCR" stroke="#0F2942" strokeWidth={2.5} />
              </LineChart>
            </Chart>
            <Chart title="Avg weight vs estimate (kg)" testId="chart-weight-history">
              <BarChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" fontSize={11} />
                <YAxis fontSize={12} domain={[0, "auto"]} />
                <Tooltip />
                <Legend />
                <Bar dataKey="avg_weight" name="Actual" fill="#0F2942" radius={[6, 6, 0, 0]} />
                <Bar dataKey="avg_estimate" name="Estimate" fill="#D4AF37" radius={[6, 6, 0, 0]} />
              </BarChart>
            </Chart>
            <Chart title="cAge (days)" testId="chart-cage-history">
              <BarChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" fontSize={11} />
                <YAxis fontSize={12} domain={["auto", "auto"]} />
                <Tooltip />
                <Bar dataKey="cage" name="cAge" fill="#0369A1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </Chart>
            <Chart title="Liveability %" testId="chart-liveability-history">
              <LineChart data={data}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" fontSize={11} />
                <YAxis fontSize={12} domain={["auto", 100]} />
                <Tooltip />
                <Line type="monotone" dataKey="liveability_pct" name="Liveability %" stroke="#059669" strokeWidth={2.5} />
              </LineChart>
            </Chart>
          </div>
        </div>
      )}
    </div>
  );
}
