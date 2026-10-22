import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { toast } from "sonner";
import { api, errMsg } from "../lib/api";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Button } from "../components/ui/button";

export default function ResetPassword() {
  const [params] = useSearchParams();
  const nav = useNavigate();
  const token = params.get("token") || "";
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (pw !== pw2) return setError("Passwords do not match");
    setBusy(true);
    setError("");
    try {
      await api.post("/auth/reset-password", { token, password: pw });
      toast.success("Password changed. Please sign in.");
      nav("/login");
    } catch (err) {
      setError(errMsg(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center p-6 sm:p-12 grain">
      <form onSubmit={submit} className="w-full max-w-md mx-auto bg-white border rounded-2xl p-8 rise" data-testid="reset-form">
        <div className="font-display font-extrabold text-3xl text-[#0F2942] mb-1">FlockPro <span className="text-[#D4AF37]">Results</span></div>
        <p className="text-slate-500 mb-6">Choose a new password</p>
        {!token ? (
          <div className="text-sm text-red-600" data-testid="reset-missing-token">This reset link is missing its code. Request a new one from the sign-in page.</div>
        ) : (
          <div className="space-y-4">
            <div><Label>New password</Label><Input className="h-12 mt-1" type="password" required minLength={6} value={pw} onChange={(e) => setPw(e.target.value)} data-testid="reset-password-input" /></div>
            <div><Label>Confirm password</Label><Input className="h-12 mt-1" type="password" required minLength={6} value={pw2} onChange={(e) => setPw2(e.target.value)} data-testid="reset-password-confirm-input" /></div>
            {error && <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2" data-testid="reset-error">{error}</div>}
            <Button disabled={busy} className="w-full h-12 rounded-full bg-[#0F2942] hover:bg-[#173A5E]" data-testid="reset-submit-btn">{busy ? "Saving…" : "Save new password"}</Button>
          </div>
        )}
        <Link to="/login" className="block mt-6 text-sm text-slate-500 hover:text-[#0F2942]" data-testid="reset-back-login">Back to sign in</Link>
      </form>
    </div>
  );
}
