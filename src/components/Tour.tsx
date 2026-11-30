import { useCallback, useEffect, useLayoutEffect, useState } from "react";
import { setState } from "../api";

/*
  APP TOUR
  Shown once after the first log in, and again from Settings > Replay the tour.
  Each step points at an element marked data-tour="...". Phones and desktops have
  different menus (bottom bar vs side bar), so the first VISIBLE match is used.
*/
const STEPS: { key: string; title: string; text: string }[] = [
  { key: "chips", title: "Your streak, coins and bait", text: "Finish a lesson every day to grow your streak. Coins and bait are rewards you earn." },
  { key: "nav-learn", title: "Learn", text: "Your lessons, one short step at a time. Start here every day." },
  { key: "nav-stories", title: "Stories", text: "Read the history of Bonny and Opobo, then test what you remember." },
  { key: "nav-videos", title: "Videos", text: "Watch and search videos about the language and the people." },
  { key: "nav-games", title: "Games", text: "Play to practise. Win rounds to earn coins." },
  { key: "nav-profile", title: "Profile", text: "See your level and badges, and edit your details." },
  { key: "bell", title: "Notifications", text: "Reminders and new badges show up here." },
  { key: "logout", title: "Settings and log out", text: "Change your daily goal or password, replay this tour, or log out any time." },
];

const visible = (key: string): HTMLElement | null => {
  const all = Array.from(document.querySelectorAll<HTMLElement>(`[data-tour="${key}"]`));
  return all.find((el) => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== "hidden") || null;
};

export default function Tour() {
  const [i, setI] = useState(0);
  const [rect, setRect] = useState<DOMRect | null>(null);
  const [steps, setSteps] = useState(STEPS);

  // keep only steps whose target exists on this screen size
  useEffect(() => {
    const t = setTimeout(() => setSteps(STEPS.filter((s) => visible(s.key))), 400);
    return () => clearTimeout(t);
  }, []);

  const step = steps[i];
  const measure = useCallback(() => {
    const el = step && visible(step.key);
    if (!el) return setRect(null);
    el.scrollIntoView({ block: "nearest", inline: "nearest" });
    setRect(el.getBoundingClientRect());
  }, [step]);

  useLayoutEffect(() => {
    measure();
    window.addEventListener("resize", measure);
    window.addEventListener("scroll", measure, true);
    return () => {
      window.removeEventListener("resize", measure);
      window.removeEventListener("scroll", measure, true);
    };
  }, [measure]);

  const done = () => setState({ toured: true });
  const next = () => (i >= steps.length - 1 ? done() : setI(i + 1));

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") done();
      if (e.key === "ArrowRight" || e.key === "Enter") next();
      if (e.key === "ArrowLeft" && i > 0) setI(i - 1);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  if (!step || !rect) return null;
  const pad = 6;
  const below = rect.top + rect.height / 2 < window.innerHeight / 2;
  const w = Math.min(320, window.innerWidth - 24);
  const left = Math.max(12, Math.min(rect.left + rect.width / 2 - w / 2, window.innerWidth - w - 12));
  const style: React.CSSProperties = below
    ? { top: rect.bottom + pad + 12, left, width: w }
    : { bottom: window.innerHeight - rect.top + pad + 12, left, width: w };
  const arrowLeft = Math.max(18, Math.min(rect.left + rect.width / 2 - left, w - 18));

  return (
    <div className="tour" role="dialog" aria-modal="true" aria-label="App tour">
      <div className="tour-spot" style={{ top: rect.top - pad, left: rect.left - pad, width: rect.width + pad * 2, height: rect.height + pad * 2 }} />
      <div className={"tour-card " + (below ? "below" : "above")} style={style} key={step.key}>
        <i className="tour-arrow" style={{ left: arrowLeft }} />
        <p className="tour-count">{i + 1} of {steps.length}</p>
        <h2 className="h3">{step.title}</h2>
        <p>{step.text}</p>
        <div className="row" style={{ justifyContent: "space-between", marginTop: 12 }}>
          <button className="link-btn" onClick={done}>Skip</button>
          <div className="row">
            {i > 0 && <button className="btn btn-secondary btn-sm" onClick={() => setI(i - 1)}>Back</button>}
            <button className="btn btn-primary btn-sm" onClick={next} autoFocus>{i >= steps.length - 1 ? "Got it" : "Next"}</button>
          </div>
        </div>
      </div>
    </div>
  );
}
