import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import AuthShell from "../components/AuthShell";
import { AuthError, exchangeSocialCode, routeFor } from "../api";

/* The provider sends people back here. The address holds either #code=... or #error=... */
export default function OAuthCallback() {
  const nav = useNavigate();
  const [error, setError] = useState("");
  const ran = useRef(false);
  useEffect(() => {
    if (ran.current) return;
    ran.current = true;
    const params = new URLSearchParams(window.location.hash.replace(/^#/, ""));
    window.history.replaceState(null, "", window.location.pathname); // remove the code from the address bar
    const code = params.get("code");
    if (!code) return setError(params.get("error") || "Sign in did not work. Please try again.");
    exchangeSocialCode(code)
      .then((u) => nav(routeFor(u), { replace: true }))
      .catch((e) => setError(e instanceof AuthError ? e.message : "Sign in did not work. Please try again."));
  }, []);
  return (
    <AuthShell>
      {error ? (
        <>
          <h1 className="h2" style={{ textAlign: "center" }}>Sign in did not finish</h1>
          <p className="error" role="alert" style={{ textAlign: "center" }}>{error}</p>
          <Link to="/login" className="btn btn-primary btn-block">Back to log in</Link>
        </>
      ) : (
        <h1 className="h2" style={{ textAlign: "center" }} role="status">Signing you in…</h1>
      )}
    </AuthShell>
  );
}
