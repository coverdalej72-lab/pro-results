import { useState } from "react";
import { ChevronDown } from "lucide-react";

const KEY = "pr-folded";
const read = () => {
  try {
    return JSON.parse(localStorage.getItem(KEY)) || {};
  } catch {
    return {};
  }
};

export const Fold = ({ id, title, sub, children }) => {
  const [open, setOpen] = useState(() => !read()[id]);
  const toggle = () => {
    const next = !open;
    localStorage.setItem(KEY, JSON.stringify({ ...read(), [id]: !next }));
    setOpen(next);
  };
  return (
    <div data-testid={`fold-${id}`}>
      <button
        type="button"
        onClick={toggle}
        aria-expanded={open}
        className="group w-full flex items-center gap-2 text-left mb-3"
        data-testid={`fold-toggle-${id}`}
      >
        <span className={`grid place-items-center w-7 h-7 rounded-full border bg-white text-[#0F2942] transition-transform duration-200 ${open ? "" : "-rotate-90"}`}>
          <ChevronDown size={16} />
        </span>
        <span className="font-display text-xl font-bold text-[#0F2942] group-hover:text-[#173A5E]">{title}</span>
        {!open && <span className="ml-auto text-xs font-semibold uppercase tracking-wider text-slate-400" data-testid={`fold-hidden-${id}`}>Hidden · tap to show</span>}
      </button>
      {open && (
        <div data-testid={`fold-body-${id}`}>
          {sub && <p className="text-sm text-slate-500 mb-4 -mt-1">{sub}</p>}
          {children}
        </div>
      )}
    </div>
  );
};
