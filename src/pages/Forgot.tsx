import { FormEvent, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import TextField from "../components/TextField";
import PasswordField from "../components/PasswordField";
import OtpInput from "../components/OtpInput";
import Icon from "../components/Icon";
import { AuthError, requestReset, resetPassword, validateEmail } from "../api";

/* FORGOT PASSWORD: email -> 6 digit code + new password. Same message whether or not the account exists. */
export default function Forgot() {
  const nav = useNavigate();
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [email, setEmail] = useState("");
  const [demoCode, setDemoCode] = useState("");
  const [code, setCode] = useState("");
  const [pw, setPw] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function send(e?: FormEvent) {
    e?.preventDefault();
    setError("");
    const v = validateEmail(email);
    if (v) return setError(v);
    setBusy(true);
    try {
      const r = await requestReset(email);
      setDemoCode(r.code);
      setStep(2);
    } catch (x) {
      if (import.meta.env.DEV) console.error("[Learn Ibani forgot-password]", x);
      setError(x instanceof AuthError ? x.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }
  async function save(e: FormEvent) {
    e.preventDefault();
    setError("");
    setBusy(true);
    try {
      await resetPassword({ email, code, password: pw, confirm });
      setStep(3);
    } catch (x) {
      setError(x instanceof AuthError ? x.message : "Something went wrong.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell compact>
      <Link to="/login" className="auth-back" aria-label="Back to log in"><Icon name="left" /></Link>
      {step === 1 && (
        <form className="stack" onSubmit={send} noValidate>
          <h1 className="h2" style={{ textAlign: "center" }}>Forgot your password?</h1>
          <p className="muted" style={{ textAlign: "center" }}>Enter your email and we will send you a 6 digit code.</p>
          <TextField id="email" label="Email" type="email" inputMode="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} error={error} />
          <button className="btn btn-primary btn-block" disabled={busy}>Send code</button>
        </form>
      )}
      {step === 2 && (
        <form className="stack" onSubmit={save} noValidate>
          <h1 className="h2" style={{ textAlign: "center" }}>Set a new password</h1>
          <p className="muted" style={{ textAlign: "center" }}>If an account exists for <b>{email}</b>, a code was sent to it.</p>
          {demoCode && <div className="notice demo"><Icon name="info" /><span>Demo mode: no real email is sent. Your code is <b className="mono">{demoCode}</b></span></div>}
          <OtpInput value={code} onChange={setCode} invalid={!!error} />
          <PasswordField id="password" label="New password" value={pw} onChange={setPw} autoComplete="new-password" showRules />
          <PasswordField id="confirm" label="Confirm new password" value={confirm} onChange={setConfirm} autoComplete="new-password" />
          {error && <p className="error" role="alert">{error}</p>}
          <button className="btn btn-primary btn-block" disabled={busy || code.length < 6}>Save new password</button>
          <button type="button" className="btn btn-ghost btn-block" onClick={() => { setStep(1); setCode(""); setError(""); }}>Use a different email</button>
        </form>
      )}
      {step === 3 && (
        <div className="stack" style={{ textAlign: "center" }}>
          <h1 className="h2">Password changed</h1>
          <p className="muted">You can now log in with your new password. Any lock on the account has been cleared.</p>
          <button className="btn btn-primary btn-block" onClick={() => nav("/login", { replace: true })}>Go to log in</button>
        </div>
      )}
    </AuthShell>
  );
}
