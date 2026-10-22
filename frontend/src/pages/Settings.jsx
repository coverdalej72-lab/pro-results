import { useEffect, useState } from "react";
import { toast } from "sonner";
import { ImageUp, Loader2, Trash2, Sun, Moon, Check } from "lucide-react";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { PageHeader } from "../components/StatCard";
import Farms from "./Farms";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Button } from "../components/ui/button";

const INTEG = [["baiada", "Baiada"], ["inghams", "Inghams"], ["other", "Other"]];

const Card = ({ title, sub, children, testId }) => (
  <div className="rounded-2xl border bg-white p-6 rise" data-testid={testId}>
    <div className="font-display text-xl font-bold text-[#0F2942]">{title}</div>
    {sub && <p className="text-sm text-slate-500 mt-1 mb-5">{sub}</p>}
    {children}
  </div>
);

const THEMES = [
  ["navy", "Navy & Gold", "#0F2942", "#D4AF37"],
  ["green", "Green Farm", "#14532D", "#EAB308"],
  ["red", "Red", "#7F1D1D", "#E5B23A"],
];

const ThemeCard = () => {
  const { user, setUser } = useAuth();
  const theme = user?.theme || "navy";
  const mode = user?.mode || "light";

  const pick = async (next) => {
    const prev = user;
    setUser({ ...user, ...next });
    try {
      const { data } = await api.put("/profile/theme", { theme, mode, ...next });
      setUser((u) => ({ ...u, ...data }));
    } catch (e) {
      setUser(prev);
      toast.error(errMsg(e));
    }
  };

  return (
    <Card title="Theme" sub="Pick your colours and light or dark mode. Saved to your account, so it follows you to any phone or computer." testId="settings-theme-card">
      <div className="grid grid-cols-3 gap-3 mb-5">
        {THEMES.map(([v, l, c1, c2]) => (
          <button key={v} type="button" onClick={() => pick({ theme: v })} data-testid={`settings-theme-${v}`}
            className={`relative rounded-xl border-2 p-3 text-left transition-colors ${theme === v ? "border-[#D4AF37]" : "border-slate-200 hover:border-slate-300"}`}>
            <div className="flex h-10 rounded-lg overflow-hidden mb-2 ring-1 ring-white/20"><span className="flex-[3]" style={{ background: c1 }} /><span className="flex-1" style={{ background: c2 }} /></div>
            <div className="text-sm font-semibold text-slate-700 leading-tight min-h-[2.5rem]">{l}</div>
            {theme === v && <Check size={14} className="absolute top-1.5 right-1.5 rounded-full bg-white text-[#0F2942] p-0.5 w-5 h-5 shadow" />}
          </button>
        ))}
      </div>
      <div className="flex gap-2">
        {[["light", "Light", Sun], ["dark", "Dark", Moon]].map(([v, l, Icon]) => (
          <button key={v} type="button" onClick={() => pick({ mode: v })} data-testid={`settings-mode-${v}`}
            className={`flex-1 h-12 rounded-xl border-2 font-semibold inline-flex items-center justify-center gap-2 transition-colors ${mode === v ? "border-[#D4AF37] bg-[#FEF3C7] text-[#0F2942]" : "border-slate-200 text-slate-500 hover:bg-slate-50"}`}>
            <Icon size={16} /> {l}
          </button>
        ))}
      </div>
    </Card>
  );
};

const BackgroundCard = () => {
  const { user, setUser, bgUrl } = useAuth();
  const [busy, setBusy] = useState(false);

  const upload = async (file) => {
    if (!file) return;
    setBusy(true);
    const fd = new FormData();
    fd.append("file", file);
    try {
      await api.post("/profile/background", fd);
      setUser({ ...user, has_background: true, _bg: Date.now() });
      toast.success("Background photo updated");
    } catch (e) {
      toast.error(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    await api.delete("/profile/background");
    setUser({ ...user, has_background: false });
    toast.success("Background photo removed");
  };

  return (
    <Card title="Background photo" sub="Shown softly behind every page so the app feels like your farm. A wide daylight or drone shot of your sheds works best." testId="settings-background-card">
      <div className="rounded-xl overflow-hidden border h-48 bg-slate-100 bg-cover bg-center mb-4" style={{ backgroundImage: `url(${bgUrl || "/my-farm.jpg"})` }} data-testid="settings-background-preview" />
      <div className="text-xs text-slate-500 mb-4" data-testid="settings-background-status">{user?.has_background ? "Using your uploaded photo" : "Using the default farm photo"}</div>
      <div className="flex flex-wrap gap-2">
        <label className="inline-flex items-center gap-2 h-11 px-5 rounded-full bg-[#0F2942] text-white text-sm font-semibold cursor-pointer hover:bg-[#173A5E] transition-colors" data-testid="settings-background-upload-btn">
          {busy ? <Loader2 size={16} className="animate-spin" /> : <ImageUp size={16} />} {busy ? "Uploading…" : "Upload photo"}
          <input type="file" accept="image/png,image/jpeg,image/webp" className="hidden" disabled={busy} onChange={(e) => { upload(e.target.files?.[0]); e.target.value = ""; }} data-testid="settings-background-input" />
        </label>
        {user?.has_background && (
          <Button variant="outline" onClick={remove} className="rounded-full h-11 text-red-600" data-testid="settings-background-remove-btn"><Trash2 size={16} /> Use default</Button>
        )}
      </div>
    </Card>
  );
};

export default function Settings() {
  const { user, setUser } = useAuth();
  const [f, setF] = useState({ name: "", business_name: "", integrator: "baiada", apply_to_farms: false });
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (user) setF((p) => ({ ...p, name: user.name || "", business_name: user.business_name || "", integrator: user.integrator || "baiada" }));
  }, [user]);

  const save = async () => {
    setBusy(true);
    try {
      const { data } = await api.put("/profile", f);
      setUser({ ...user, ...data });
      setF((p) => ({ ...p, apply_to_farms: false }));
      toast.success(f.apply_to_farms ? "Profile saved and integrator applied to all your farms" : "Profile saved");
    } catch (e) {
      toast.error(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <PageHeader eyebrow="Settings" title="Farm profile" />
      <div className="grid lg:grid-cols-2 gap-6 items-start">
        <Card title="Your details" sub="Who you are and who you grow for." testId="settings-profile-card">
          <div className="space-y-4">
            <div><Label>Your name</Label><Input className="h-11 mt-1" value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} data-testid="settings-name-input" /></div>
            <div><Label>Farm / business name</Label><Input className="h-11 mt-1" placeholder="e.g. Double B Poultry" value={f.business_name} onChange={(e) => setF({ ...f, business_name: e.target.value })} data-testid="settings-business-input" /></div>
            <div>
              <Label>I grow for</Label>
              <div className="flex gap-2 mt-2">
                {INTEG.map(([v, l]) => (
                  <button key={v} type="button" onClick={() => setF({ ...f, integrator: v })} data-testid={`settings-integrator-${v}`}
                    className={`flex-1 h-12 rounded-xl border-2 font-semibold transition-colors ${f.integrator === v ? "border-[#D4AF37] bg-[#FEF3C7] text-[#0F2942]" : "border-slate-200 text-slate-500 hover:bg-slate-50"}`}>
                    {l}
                  </button>
                ))}
              </div>
              <p className="text-xs text-slate-500 mt-2">Baiada shows CFCR first, Inghams shows FCR first. New farms start with this choice.</p>
            </div>
            <label className="flex items-center gap-2 text-sm text-slate-700 cursor-pointer">
              <input type="checkbox" className="accent-[#0F2942] w-4 h-4" checked={f.apply_to_farms} onChange={(e) => setF({ ...f, apply_to_farms: e.target.checked })} data-testid="settings-apply-farms-checkbox" />
              Also set all my existing farms to this integrator
            </label>
            <Button onClick={save} disabled={busy} className="rounded-full h-11 bg-[#0F2942] hover:bg-[#173A5E]" data-testid="settings-save-btn">{busy ? "Saving…" : "Save profile"}</Button>
          </div>
        </Card>
        <BackgroundCard />
        <ThemeCard />
      </div>
      <div className="mt-12" data-testid="settings-farms-section">
        <Farms />
      </div>
    </div>
  );
}
