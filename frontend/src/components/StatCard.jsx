export const StatCard = ({ label, value, sub, tone = "default", testId, delay = 0 }) => {
  const tones = {
    default: "bg-white border-slate-200",
    navy: "bg-[#0F2942] border-[#0F2942] text-white",
    gold: "bg-[#FEF3C7] border-[#D4AF37]/50",
  };
  return (
    <div
      className={`rise rounded-2xl border p-5 ${tones[tone]}`}
      style={{ animationDelay: `${delay}ms` }}
      data-testid={testId}
    >
      <div className={`text-[11px] font-bold uppercase tracking-wider ${tone === "navy" ? "text-[#D4AF37]" : "text-slate-500"}`}>
        {label}
      </div>
      <div className="font-num text-2xl sm:text-3xl font-bold mt-2 tracking-tight">{value}</div>
      {sub && <div className={`text-xs mt-1 ${tone === "navy" ? "text-slate-300" : "text-slate-500"}`}>{sub}</div>}
    </div>
  );
};

export const PageHeader = ({ eyebrow, title, children }) => (
  <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8 rise">
    <div>
      {eyebrow && <div className="text-xs font-bold uppercase tracking-[0.2em] text-[#D4AF37] mb-2">{eyebrow}</div>}
      <h1 className="font-display text-3xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight text-[#0F2942]">{title}</h1>
    </div>
    <div className="flex flex-wrap gap-2">{children}</div>
  </div>
);

export const Empty = ({ title, text, children, testId }) => (
  <div className="rounded-2xl border-2 border-dashed border-slate-200 bg-white p-10 text-left grain" data-testid={testId}>
    <div className="font-display text-xl font-bold text-[#0F2942]">{title}</div>
    <p className="text-slate-500 mt-1 mb-5 max-w-lg">{text}</p>
    {children}
  </div>
);
