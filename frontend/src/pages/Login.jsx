import { useState } from "react";
import { Navigate } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Button } from "../components/ui/button";
import { Eye, EyeOff } from "lucide-react";

const HERO = "/my-farm.jpg";

export default function Login() {
  const { user, login } = useAuth();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ email: "", password: "", name: "" });
  const [busy, setBusy] = useState(false);
  const [show, setShow] = useState(false);
  const [error, setError] = useState("");
  const [sent, setSent] = useState("");
  if (user) return <Navigate to="/" replace />;

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      if (mode === "forgot") {
        const { data } = await api.post("/auth/forgot-password", { email: form.email.trim() });
        setSent(data.message);
        return;
      }
      const { data } = await api.post(`/auth/${mode}`, { ...form, email: form.email.trim() });
      login(data);
    } catch (err) {
      setError(errMsg(err));
      toast.error(errMsg(err));
    } finally {
      setBusy(false);
    }
  };
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      <div className="relative hidden lg:block bg-[#0F2942]">
        <img src={HERO} alt="Modern poultry farm with solar-roofed sheds and feed silos" className="absolute inset-0 w-full h-full object-cover" data-testid="login-hero-image" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#0F2942] via-[#0F2942]/50 to-transparent" />
        <div className="relative z-10 p-14 h-full flex flex-col justify-end text-white">
          <div className="text-[#D4AF37] font-bold uppercase tracking-[0.25em] text-xs mb-4">The future of farming</div>
          <h2 className="font-display text-5xl font-extrabold leading-[1.05] max-w-md">Paste the catch. Get your results.</h2>
          <p className="text-slate-300 mt-4 max-w-md">FCR, CFCR, cAge, liveability and estimate vs actual for every shed, every batch.</p>
        </div>
      </div>
      <div className="flex items-center p-6 sm:p-12">
        <form onSubmit={submit} className="w-full max-w-md rise" data-testid="auth-form">
          <div className="font-display font-extrabold text-3xl text-[#0F2942] mb-1">
            FlockPro <span className="text-[#D4AF37]">Results</span>
          </div>
          <p className="text-slate-500 mb-8">{mode === "login" ? "Sign in to your farms" : mode === "register" ? "Create your grower account" : "Enter your email and we'll send you a reset link"}</p>
          <div className="flex gap-1 p-1 bg-slate-100 rounded-full mb-6 w-fit">
            {["login", "register"].map((m) => (
              <button type="button" key={m} onClick={() => { setMode(m); setError(""); setSent(""); }} data-testid={`auth-tab-${m}`}
                className={`px-5 py-2 rounded-full text-sm font-semibold transition-colors ${mode === m ? "bg-white shadow text-[#0F2942]" : "text-slate-500"}`}>
                {m === "login" ? "Sign in" : "Register"}
              </button>
            ))}
          </div>
          <div className="space-y-4">
            {mode === "register" && (
              <div><Label>Name</Label><Input className="h-12 mt-1" value={form.name} onChange={set("name")} data-testid="auth-name-input" /></div>
            )}
            <div><Label>Email</Label><Input className="h-12 mt-1" type="email" required value={form.email} onChange={set("email")} data-testid="auth-email-input" /></div>
            {mode !== "forgot" && (
            <div>
              <div className="flex justify-between items-center">
                <Label>Password</Label>
                {mode === "login" && (
                  <button type="button" onClick={() => { setMode("forgot"); setError(""); setSent(""); }} className="text-xs font-semibold text-[#0F2942] hover:text-[#D4AF37]" data-testid="auth-forgot-link">Forgot password?</button>
                )}
              </div>
              <div className="relative mt-1">
                <Input className="h-12 pr-12" type={show ? "text" : "password"} required minLength={6} value={form.password} onChange={set("password")} data-testid="auth-password-input" />
                <button type="button" onClick={() => setShow(!show)} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-[#0F2942]" data-testid="auth-toggle-password-btn" aria-label={show ? "Hide password" : "Show password"}>
                  {show ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>
            )}
            {sent && <div className="text-sm text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg px-3 py-2" data-testid="auth-forgot-sent">{sent} Check your inbox (and junk folder).</div>}
            {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2" data-testid="auth-error">{error}</div>}
            <Button disabled={busy} className="w-full h-12 rounded-full bg-[#0F2942] hover:bg-[#173A5E] text-base" data-testid="auth-submit-btn">
              {busy ? "Please wait…" : mode === "login" ? "Sign in" : mode === "register" ? "Create account" : "Send reset link"}
            </Button>
            {mode === "forgot" && (
              <button type="button" onClick={() => { setMode("login"); setSent(""); setError(""); }} className="text-sm text-slate-500 hover:text-[#0F2942]" data-testid="auth-back-login">Back to sign in</button>
            )}
          </div>
        </form>
      </div>
    </div>
  );
}
