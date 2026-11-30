import { useEffect, useState } from "react";
import { Provider, SOCIAL_AVAILABLE, getProviders, startSocialLogin } from "../api";

/*
  Sign up with Google, Facebook or LinkedIn. Shown under the Create account button, sign up screen only
  (the same buttons also sign returning people in).
  Works when the backend is running AND that provider's keys are set in backend/.env.
  Otherwise the button is switched off, with a short reason.
*/
const LIST: { id: Provider; label: string; glyph: string; color: string }[] = [
  { id: "google", label: "Google", glyph: "G", color: "#ea4335" },
  { id: "facebook", label: "Facebook", glyph: "f", color: "#1877f2" },
  { id: "linkedin", label: "LinkedIn", glyph: "in", color: "#0a66c2" },
];

export default function SocialButtons() {
  const [on, setOn] = useState<Record<Provider, boolean>>({ google: false, facebook: false, linkedin: false });
  useEffect(() => {
    getProviders().then(setOn);
  }, []);
  const anyOff = LIST.some((p) => !on[p.id]);
  return (
    <div className="stack" style={{ gap: 10 }}>
      <div className="or"><span>or sign up with</span></div>
      <div className="social-row">
        {LIST.map((p) => (
          <button key={p.id} type="button" className="btn btn-secondary social" disabled={!on[p.id]}
            aria-label={`Continue with ${p.label}`} title={`Continue with ${p.label}`} onClick={() => startSocialLogin(p.id)}>
            <span className="social-glyph" style={{ background: p.color }} aria-hidden="true">{p.glyph}</span>
            <span className="social-name">{p.label}</span>
          </button>
        ))}
      </div>
      {anyOff && (
        <p className="hint" style={{ textAlign: "center" }}>
          {SOCIAL_AVAILABLE ? "Greyed out options are not set up yet." : "Switches on when the app is connected to the server."}
        </p>
      )}
    </div>
  );
}
