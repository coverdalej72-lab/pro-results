import { fmt, fmtInt } from "../../lib/api";

const d = (iso) => (iso ? iso.split("-").reverse().join("/") : "—");

const Row = ({ l, v, hi, testId }) => (
  <div className="flex justify-between border-t px-4 py-2 text-sm">
    <span className="text-slate-600">{l}</span>
    <span className={`font-num font-bold ${hi ? "text-[#0369A1]" : ""}`} data-testid={testId}>{v}</span>
  </div>
);

const Section = ({ title, children }) => (
  <div>
    <div className="px-4 py-2 bg-slate-50 text-[11px] font-bold uppercase tracking-wider text-[#0F2942] border-t">{title}</div>
    {children}
  </div>
);

export const SettlementCard = ({ data }) => {
  const { batch, farm, totals: t } = data;
  return (
    <div className="rounded-2xl border bg-white overflow-hidden max-w-md" data-testid="settlement-card">
      <div className="bg-[#0F2942] text-white px-4 py-3 text-center">
        <div className="font-display font-extrabold uppercase">Farm {farm.name}</div>
        <div className="text-xs text-[#D4AF37] font-bold uppercase tracking-wider">Batch {batch.entity || batch.name}</div>
      </div>
      <Section title="Placed">
        <Row l="Date" v={d(batch.placement_date)} />
        <Row l="Birds" v={fmtInt(t.placed)} testId="settle-placed" />
      </Section>
      <Section title="Settled">
        <Row l="Date - 1st birds" v={d(t.first_catch)} />
        <Row l="Date - last birds" v={d(t.last_catch)} />
        <Row l="Birds" v={fmtInt(t.caught)} />
        <Row l="Kg" v={fmtInt(Math.round(t.total_kg))} />
        <Row l="Ave L/WT" v={fmt(t.avg_weight, 3)} hi testId="settle-avg-wt" />
        <Row l="Ave age (days)" v={fmt(t.avg_age, 2)} testId="settle-avg-age" />
        <Row l={`Correct age to ${t.std_weight}`} v={fmt(t.cage, 2)} hi testId="settle-cage" />
      </Section>
      <Section title="Mortality">
        <Row l="Birds" v={fmtInt(t.settled_morts)} hi testId="settle-morts" />
        <Row l="%" v={fmt(t.settled_morts_pct, 2)} hi />
        <Row l="7 day mort %" v={t.morts7_pct != null ? `${fmt(t.morts7_pct, 3)}%` : "—"} hi testId="settle-morts7" />
        <Row l="Total cards morts" v={fmtInt(t.card_morts)} />
        <Row l="Variance" v={fmtInt(t.variance)} testId="settle-variance" />
        <Row l="Variance %" v={t.variance_pct != null ? `${fmt(t.variance_pct, 3)}%` : "—"} />
      </Section>
      <Section title="Feed">
        <Row l="Kilos used" v={fmtInt(Math.round(t.feed_used))} />
        <Row l="Feed conversion" v={fmt(t.fcr, 3)} hi testId="settle-fcr" />
        <Row l={`CFCR to ${t.std_weight}`} v={fmt(t.cfcr, 3)} hi testId="settle-cfcr" />
      </Section>
    </div>
  );
};
