import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import BrandFooter from "../components/BrandFooter";
import PasswordField from "../components/PasswordField";
import { AuthError, changePassword, deleteAccount, getTimeOptions, logOut, exportMyData, reportMistake, resetProgress, setState as setAppState, updateUser, useAppState } from "../api";
import { ThemeMode, useTheme } from "../theme/ThemeProvider";

const MODES: { id: ThemeMode; label: string }[] = [
  { id: "light", label: "Light" },
  { id: "dark", label: "Dark" },
  { id: "system", label: "System" },
];

function ChangePassword() {
  const [open, setOpen] = useState(false);
  const [cur, setCur] = useState("");
  const [pw, setPw] = useState("");
  const [confirm, setConfirm] = useState("");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      await changePassword({ current: cur, password: pw, confirm });
      setMsg({ ok: true, text: "Password changed. Other devices have been signed out." });
      setCur(""); setPw(""); setConfirm(""); setOpen(false);
    } catch (err) {
      setMsg({ ok: false, text: err instanceof AuthError ? err.message : "Something went wrong. Please try again." });
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="stack">
      {msg && <p className={msg.ok ? "success" : "error"} role={msg.ok ? "status" : "alert"}>{msg.text}</p>}
      {open ? (
        <form className="stack" onSubmit={save} noValidate>
          <PasswordField id="cur-pw" label="Current password" value={cur} onChange={setCur} autoComplete="current-password" />
          <PasswordField id="new-pw" label="New password" value={pw} onChange={setPw} autoComplete="new-password" showRules />
          <PasswordField id="new-pw2" label="Confirm new password" value={confirm} onChange={setConfirm} autoComplete="new-password" />
          <div className="row" style={{ flexWrap: "wrap" }}>
            <button className="btn btn-primary btn-sm" disabled={busy}>Save password</button>
            <button type="button" className="btn btn-secondary btn-sm" onClick={() => { setOpen(false); setMsg(null); }}>Cancel</button>
          </div>
          <p className="hint">Signed up with Google, Facebook or LinkedIn and never set a password? Log out and use “Forgot password” to create one.</p>
        </form>
      ) : (
        <div><button className="btn btn-secondary btn-sm" onClick={() => setOpen(true)}>Change password</button></div>
      )}
    </div>
  );
}

function DeleteAccount() {
  const [open, setOpen] = useState(false);
  const [pw, setPw] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const nav = useNavigate();
  async function go(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await deleteAccount(pw);
      nav("/", { replace: true });
    } catch (err) {
      setError(err instanceof AuthError ? err.message : "Something went wrong. Please try again.");
      setBusy(false);
    }
  }
  return open ? (
    <form className="stack" onSubmit={go} noValidate>
      <p style={{ fontWeight: 600 }}>This deletes your account, streak, coins and badges. It cannot be undone.</p>
      <PasswordField id="del-pw" label="Type your password to confirm" value={pw} onChange={setPw} autoComplete="current-password" />
      {error && <p className="error" role="alert">{error}</p>}
      <div className="row" style={{ flexWrap: "wrap" }}>
        <button className="btn btn-primary btn-sm" disabled={busy}>Delete my account</button>
        <button type="button" className="btn btn-secondary btn-sm" onClick={() => { setOpen(false); setPw(""); setError(""); }}>Cancel</button>
      </div>
    </form>
  ) : (
    <div><button className="btn btn-secondary btn-sm" onClick={() => setOpen(true)}>Delete my account</button></div>
  );
}

function ReportMistake() {
  const [text, setText] = useState("");
  const [state, setState] = useState<"idle" | "sent" | string>("idle");
  async function send(e: React.FormEvent) {
    e.preventDefault();
    try {
      await reportMistake(window.location.pathname, text);
      setText("");
      setState("sent");
    } catch (err) {
      setState(err instanceof AuthError ? err.message : "Could not send. Please try again.");
    }
  }
  return (
    <form className="stack" onSubmit={send}>
      <div className="field">
        <label htmlFor="report">What is wrong? Tell us the word, lesson or story.</label>
        <textarea id="report" rows={3} maxLength={1000} value={text} onChange={(e) => { setText(e.target.value); setState("idle"); }} />
      </div>
      {state === "sent" && <p className="success" role="status">Thank you. We will check it with a speaker.</p>}
      {state !== "idle" && state !== "sent" && <p className="error" role="alert">{state}</p>}
      <div><button className="btn btn-secondary btn-sm">Send report</button></div>
    </form>
  );
}

export default function Settings() {
  const { user } = useAppState();
  const { mode, setMode } = useTheme();
  const nav = useNavigate();
  const [confirmReset, setConfirmReset] = useState(false);

  return (
    <>
      <h1 className="display">Settings</h1>

      <div className="card stack">
        <div>
          <h2 className="h3">Appearance</h2>
          <p className="muted">Choose light or dark, or follow your device.</p>
        </div>
        <div>
          <div className="segmented" role="group" aria-label="Theme">
            {MODES.map((m) => (
              <button key={m.id} aria-pressed={mode === m.id} onClick={() => setMode(m.id)}>
                {m.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="card stack">
        <div>
          <h2 className="h3">Daily goal</h2>
          <p className="muted">How long you want to learn each day.</p>
        </div>
        <div>
          <div className="segmented" role="group" aria-label="Daily goal in minutes">
            {getTimeOptions().map((o) => (
              <button key={o.minutes} aria-pressed={user?.dailyMinutes === o.minutes} onClick={() => updateUser({ dailyMinutes: o.minutes })}>
                {o.minutes} min
              </button>
            ))}
          </div>
        </div>
        <div className="row" style={{ flexWrap: "wrap" }}>
          <Link to="/profile" className="btn btn-secondary btn-sm">
            Edit my profile
          </Link>
          <Link to="/path" className="btn btn-secondary btn-sm">
            Change my path
          </Link>
        </div>
      </div>

      {!user?.guest && (
        <div className="card stack">
          <div>
            <h2 className="h3">Notifications</h2>
            <p className="muted">Choose what we remind you about.</p>
          </div>
          <label className="check">
            <input type="checkbox" checked={user?.remindDaily !== false} onChange={(e) => updateUser({ remindDaily: e.target.checked })} />
            Streak reminders in the app
          </label>
          <label className="check">
            <input type="checkbox" checked={!!user?.notifyEmail} onChange={(e) => updateUser({ notifyEmail: e.target.checked })} />
            Reminder emails (when email sending is switched on)
          </label>
        </div>
      )}

      <div className="card stack">
        <div>
          <h2 className="h3">Report a mistake</h2>
          <p className="muted">Spotted a wrong spelling, meaning or fact? Your report helps us get the language right.</p>
        </div>
        <ReportMistake />
      </div>

      <div className="card stack">
        <div>
          <h2 className="h3">Your progress</h2>
          <p className="muted">Reset your streak, coins, bait and finished lessons on this device.</p>
        </div>
        {confirmReset ? (
          <div className="row" style={{ flexWrap: "wrap" }}>
            <span style={{ fontWeight: 600 }}>Reset everything?</span>
            <button
              className="btn btn-primary btn-sm"
              onClick={() => {
                resetProgress();
                setConfirmReset(false);
              }}
            >
              Yes, reset
            </button>
            <button className="btn btn-secondary btn-sm" onClick={() => setConfirmReset(false)}>
              Cancel
            </button>
          </div>
        ) : (
          <div>
            <button className="btn btn-secondary btn-sm" onClick={() => setConfirmReset(true)}>
              Reset progress
            </button>
          </div>
        )}
      </div>

      <div className="card stack">
        <div>
          <h2 className="h3">Account</h2>
          <p className="muted">
            {user?.guest ? "You are using Learn Ibani as a guest." : `Signed in as ${user?.email}.`}
          </p>
        </div>
        <div className="row" style={{ flexWrap: "wrap" }}>
          {user?.guest && (
            <button
              className="btn btn-primary btn-sm"
              onClick={() => {
                logOut();
                nav("/signup");
              }}
            >
              Create an account
            </button>
          )}
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => {
              logOut();
              nav("/", { replace: true });
            }}
          >
            Log out
          </button>
        </div>
        {!user?.guest && (
          <>
            <hr className="rule" />
            <h3 className="h3">Password</h3>
            <ChangePassword />
            <hr className="rule" />
            <h3 className="h3">Your data</h3>
            <p className="muted">Download a copy of what we hold about you. <Link to="/privacy" className="link">Privacy Policy</Link></p>
            <div>
              <button className="btn btn-secondary btn-sm" onClick={async () => {
                try {
                  const data = await exportMyData();
                  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
                  const a = document.createElement("a");
                  a.href = url;
                  a.download = "learn-ibani-my-data.json";
                  a.click();
                  setTimeout(() => URL.revokeObjectURL(url), 1000);
                } catch {}
              }}>Download my data</button>
            </div>
            <hr className="rule" />
            <h3 className="h3">Delete account</h3>
            <DeleteAccount />
          </>
        )}
      </div>
      <div className="card stack">
        <div>
          <h2 className="h3">Take the tour</h2>
          <p className="muted">See again how to move around the app.</p>
        </div>
        <div>
          <button className="btn btn-secondary btn-sm" onClick={() => { setAppState({ toured: false }); nav("/home"); }}>Replay the tour</button>
        </div>
      </div>

      <BrandFooter tone="normal" />
    </>
  );
}
