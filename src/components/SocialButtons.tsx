import { useEffect, useState } from "react";
import { Provider, getProviders, startSocialLogin } from "../api";

/*
  Sign up with Google, Facebook or LinkedIn.
  A button only appears when it will really work: the app is connected to the server AND that provider's keys are
  set in the server's settings. When none is set up the whole block is hidden, so nobody taps a dead button.
*/
const LIST: { id: Provider; label: string; glyph: string; color: string }[] = [
  { id: "google", label: "Google", glyph: "G", color: "#ea4335" },
  { id: "facebook", label: "Facebook", glyph: "f", color: "#1877f2" },
  { id: "linkedin", label: "LinkedIn", glyph: "in", color: "#0a66c2" },
];

export default function SocialButtons() {
  const [on, setOn] = useState<Record<Provider, boolean> | null>(null);
  useEffect(() => {
    let alive = true;
    getProviders().then((p) => alive && setOn(p));
    return () => {
      alive = false;
    };
  }, []);
  const ready = on ? LIST.filter((p) => on[p.id]) : [];
  if (!ready.length) return null;
  return (
    <div className="stack" style={{ gap: 10 }}>
      <div className="or"><span>or continue with</span></div>
      <div className="social-row">
        {ready.map((p) => (
          <button key={p.id} type="button" className="btn btn-secondary social"
            aria-label={`Continue with ${p.label}`} title={`Continue with ${p.label}`} onClick={() => startSocialLogin(p.id)}>
            <span className="social-glyph" style={{ background: p.color }} aria-hidden="true">{p.glyph}</span>
            <span className="social-name">{p.label}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
