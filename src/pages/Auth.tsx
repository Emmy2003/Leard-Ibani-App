import { FormEvent, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import Logo from "../components/Logo";
import TextField from "../components/TextField";
import PasswordField from "../components/PasswordField";
import Icon from "../components/Icon";
import SocialButtons from "../components/SocialButtons";
import {
  AuthError, continueAsGuest, formatRemaining, lockRemaining, logIn, routeFor, signUp,
  validateEmail, validateName, validatePassword,
} from "../api";

/*
  SIGN UP and LOG IN.
  Field checks run when you leave a field and again on submit.
  Log in: 4 wrong passwords locks the account for 1 hour (2 hours if it happens again).
  NOTE: this runs in the browser for the demo. The same rules must be enforced by the
  Python backend, because a browser can be tampered with.
*/
export default function Auth({ mode }: { mode: "signup" | "login" }) {
  const nav = useNavigate();
  const signup = mode === "signup";
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [terms, setTerms] = useState(false);
  const [touched, setTouched] = useState<Record<string, boolean>>({});
  const [formError, setFormError] = useState("");
  const [busy, setBusy] = useState(false);
  const [, tick] = useState(0);

  const touch = (k: string) => setTouched((t) => ({ ...t, [k]: true }));
  const lockMs = !signup && validateEmail(email) === "" ? lockRemaining(email) : 0;

  useEffect(() => {
    if (lockMs <= 0) return;
    const t = window.setInterval(() => tick((n) => n + 1), 1000);
    return () => window.clearInterval(t);
  }, [lockMs > 0]);

  const errs = {
    name: signup ? validateName(name) : "",
    email: validateEmail(email),
    password: signup ? (validatePassword(password).ok ? "" : "Your password does not meet all the rules.") : password ? "" : "Enter your password.",
    confirm: signup ? (confirm && confirm === password ? "" : confirm ? "The two passwords do not match." : "Confirm your password.") : "",
    terms: signup && !terms ? "Please tick this box to continue." : "",
  };
  const show = (k: keyof typeof errs) => (touched[k] ? errs[k] : "");

  async function submit(e: FormEvent) {
    e.preventDefault();
    setFormError("");
    setTouched({ name: true, email: true, password: true, confirm: true, terms: true });
    if (Object.values(errs).some(Boolean)) return;
    setBusy(true);
    try {
      const user = signup ? await signUp({ name, email, password, confirm }) : await logIn({ email, password });
      nav(routeFor(user), { replace: true });
    } catch (err) {
      if (import.meta.env.DEV) console.error("[Learn Ibani auth]", err);
      setFormError(
        err instanceof AuthError
          ? err.message
          : err instanceof Error
            ? err.message
            : "Something went wrong. Please try again."
      );
      if (!signup) {
        window.setTimeout(() => document.getElementById("password")?.focus(), 0);
        setPassword("");
        setTouched((t) => ({ ...t, password: false }));
      }
    } finally {
      setBusy(false);
    }
  }

  async function guest() {
    const u = await continueAsGuest();
    nav(routeFor(u), { replace: true });
  }

  return (
    <AuthShell compact={signup}>
      <div style={{ display: "flex", justifyContent: "center" }}>
        <Logo size={signup ? 32 : 44} stacked tone="onDark" link={false} />
      </div>
      <h1 className="h2" style={{ textAlign: "center" }}>{signup ? "Create your account" : "Welcome back"}</h1>

      <form className="stack" onSubmit={submit} noValidate>
        {signup && (
          <TextField id="name" label="Full name" autoComplete="name" value={name}
            onChange={(e) => setName(e.target.value)} onBlur={() => touch("name")} error={show("name")} />
        )}
        <TextField id="email" label="Email" type="email" inputMode="email" autoComplete="email" value={email}
          onChange={(e) => setEmail(e.target.value)} onBlur={() => touch("email")} error={show("email")} />
        <PasswordField id="password" label="Password" value={password} onChange={setPassword}
          onBlur={() => touch("password")} error={show("password")} showRules={signup}
          autoComplete={signup ? "new-password" : "current-password"} />
        {!signup && (
          <p style={{ textAlign: "right", marginTop: -6 }}>
            <Link to="/forgot" className="link auth-forgot-link">Forgot password?</Link>
          </p>
        )}
        {signup && (
          <PasswordField id="confirm" label="Confirm password" value={confirm} onChange={setConfirm}
            onBlur={() => touch("confirm")} error={show("confirm")} autoComplete="new-password" />
        )}
        {signup && (
          <div className="field">
            <label className="check">
              <input type="checkbox" checked={terms} onChange={(e) => setTerms(e.target.checked)} onBlur={() => touch("terms")} />
              <span>I agree to the <Link to="/terms" target="_blank" className="link">Terms</Link> and <Link to="/privacy" target="_blank" className="link">Privacy Policy</Link>. I am 18 or older, or my parent or guardian agrees.</span>
            </label>
            {show("terms") && <p className="error" role="alert">{show("terms")}</p>}
          </div>
        )}

        {lockMs > 0 && (
          <div className="notice warn" role="alert">
            <Icon name="clock" />
            <span>
              Too many wrong attempts. For your safety this account is locked. Try again in <b>{formatRemaining(lockMs)}</b>.
            </span>
          </div>
        )}
        {formError && lockMs <= 0 && <p className="error" role="alert">{formError}</p>}

        <button className="btn btn-primary btn-block" disabled={busy || lockMs > 0}>
          {busy ? "Please wait…" : signup ? "Create account" : "Log in"}
        </button>
      </form>

      {signup && <SocialButtons />}

      <p style={{ textAlign: "center" }}>
        {signup ? (
          <>Already have an account? <Link to="/login" className="link">Log in</Link></>
        ) : (
          <>New here? <Link to="/signup" className="link">Create an account</Link></>
        )}
      </p>
      <button className="btn btn-ghost btn-block" onClick={guest}>Continue as guest</button>
    </AuthShell>
  );
}
