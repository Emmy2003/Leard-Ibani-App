import { useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import OtpInput from "../components/OtpInput";
import Icon from "../components/Icon";
import {
  AuthError, OTP_RESEND_MS, cancelOtp, logOut, maskTarget, resendOtp, routeFor, sendOtp, useAppState, verifyOtp,
} from "../api";

/*
  VERIFY: send the code by email and enter the 6 digit code.
  In this demo the code is shown on screen.
*/
export default function Verify() {
  const nav = useNavigate();
  const { user, pending } = useAppState();
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    if (!pending) return;
    const t = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(t);
  }, [pending]);

  if (!user) return <Navigate to="/" replace />;
  if (user.guest || user.verified) return <Navigate to={routeFor(user)} replace />;

  async function send() {
    setError("");
    try {
      await sendOtp("email", user!.email);
      setCode("");
    } catch (e) {
      setError(e instanceof AuthError ? e.message : "Could not send the code.");
    }
  }
  async function verify(c = code) {
    setError("");
    try {
      const u = await verifyOtp(c);
      nav(routeFor(u), { replace: true });
    } catch (e) {
      setError(e instanceof AuthError ? e.message : "Could not check the code.");
      if (e instanceof AuthError && e.code === "wrong") setCode("");
    }
  }
  async function again() {
    setError(""); setInfo("");
    try {
      await resendOtp();
      setCode("");
      setInfo("A new code was sent.");
    } catch (e) {
      setError(e instanceof AuthError ? e.message : "Could not resend.");
    }
  }

  const resendIn = pending ? Math.max(0, Math.ceil((pending.sentAt + OTP_RESEND_MS - now) / 1000)) : 0;
  const expiresIn = pending ? Math.max(0, Math.ceil((pending.expiresAt - now) / 1000)) : 0;

  return (
    <AuthShell>
      {!pending ? (
        <>
          <h1 className="h2" style={{ textAlign: "center" }}>Verify your account</h1>
          <p className="muted" style={{ textAlign: "center" }}>Receive your 6 digit code by email.</p>
          <div className="option" aria-label="Email delivery">
            <span className="option-icon"><Icon name="mail" size={22} /></span>
            <span className="grow">
              <b>Email</b>
              <span className="muted">{maskTarget("email", user.email)}</span>
            </span>
          </div>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="btn btn-primary btn-block" onClick={send}>Send code</button>
          <button className="btn btn-ghost btn-block" onClick={() => { logOut(); nav("/login", { replace: true }); }}>Use a different account</button>
        </>
      ) : (
        <>
          <h1 className="h2" style={{ textAlign: "center" }}>Enter your code</h1>
          <p className="muted" style={{ textAlign: "center", overflowWrap: "anywhere", wordBreak: "break-word" }}>
            We sent a 6 digit code by email to <b style={{ overflowWrap: "anywhere", wordBreak: "break-word" }}>{maskTarget(pending.method, pending.target)}</b>.
          </p>
          {pending.code && (
            <div className="notice demo">
              <Icon name="info" />
              <span>Demo mode: no real message is sent. Your code is <b className="mono">{pending.code}</b></span>
            </div>
          )}
          <OtpInput value={code} onChange={(v) => { setCode(v); if (v.length === 6) verify(v); }} invalid={!!error} />
          <p className="muted" style={{ textAlign: "center" }}>
            {expiresIn > 0 ? `Code expires in ${Math.floor(expiresIn / 60)}:${String(expiresIn % 60).padStart(2, "0")}` : "This code has expired."}
          </p>
          {error && <p className="error" role="alert" style={{ textAlign: "center" }}>{error}</p>}
          {info && !error && <p className="muted" role="status" style={{ textAlign: "center" }}>{info}</p>}
          <button className="btn btn-primary btn-block" disabled={code.length < 6} onClick={() => verify()}>Verify</button>
          <button className="btn btn-secondary btn-block" disabled={resendIn > 0} onClick={again}>
            {resendIn > 0 ? `Resend code in ${resendIn}s` : "Resend code"}
          </button>
          <button className="btn btn-ghost btn-block" onClick={() => { cancelOtp(); setError(""); setCode(""); }}>Choose another way</button>
        </>
      )}
    </AuthShell>
  );
}
