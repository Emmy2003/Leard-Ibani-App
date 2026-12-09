import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Icon from "../components/Icon";
import { getGoals, getLevelChoices, getTimeOptions, updateUser } from "../api";

/* SETUP: goal, level, daily time (nothing preselected), quick tour. */
const STEPS = 4;

export default function Setup() {
  const nav = useNavigate();
  const goals = getGoals();
  const levels = getLevelChoices();
  const times = getTimeOptions();
  const [step, setStep] = useState(0);
  const [goal, setGoal] = useState("");
  const [level, setLevel] = useState("");
  const [minutes, setMinutes] = useState<number | null>(null);

  const canContinue = step === 0 ? !!goal : step === 1 ? !!level : step === 2 ? minutes !== null : true;

  function next() {
    if (step < STEPS - 1) setStep(step + 1);
    else {
      updateUser({ goal, level, dailyMinutes: minutes ?? 10 });
      nav("/home", { replace: true });
    }
  }

  return (
    <div className="ob ob-setup">
      <div className="ob-inner">
        <div className="ob-top">
          <button className="btn btn-ghost btn-sm" onClick={() => (step === 0 ? nav("/path") : setStep(step - 1))} aria-label="Back">
            <Icon name="left" />
          </button>
          <div className="progress grow" style={{ margin: "0 12px" }} aria-hidden="true">
            <i style={{ width: `${((step + 1) / STEPS) * 100}%` }} />
          </div>
          <span className="label">{step + 1} / {STEPS}</span>
        </div>

        {step === 0 && (
          <>
            <h1 className="display">Why are you learning Ibani?</h1>
            <div className="stack setup-options">
              {goals.map((g) => (
                <button key={g.id} className="option" aria-pressed={goal === g.id} onClick={() => setGoal(g.id)}>
                  <b className="grow">{g.label}</b>
                </button>
              ))}
            </div>
          </>
        )}
        {step === 1 && (
          <>
            <h1 className="display">How much Ibani do you know?</h1>
            <div className="stack setup-options">
              {levels.map((l) => (
                <button key={l.id} className="option" aria-pressed={level === l.id} onClick={() => setLevel(l.id)}>
                  <span className="grow"><b>{l.label}</b><span className="muted">{l.hint}</span></span>
                </button>
              ))}
            </div>
          </>
        )}
        {step === 2 && (
          <>
            <h1 className="display">How much time can you give each day?</h1>
            <p className="muted">Pick what fits your life. You can change it any time in your profile.</p>
            <div className="stack setup-options" role="radiogroup" aria-label="Daily time">
              {times.map((t) => (
                <button key={t.minutes} role="radio" aria-checked={minutes === t.minutes} className="option"
                  aria-pressed={minutes === t.minutes} onClick={() => setMinutes(t.minutes)}>
                  <span className="option-icon"><Icon name="clock" size={22} /></span>
                  <span className="grow"><b>{t.label}</b><span className="muted">{t.hint}</span></span>
                </button>
              ))}
            </div>
          </>
        )}
        {step === 3 && (
          <>
            <h1 className="display">Quick tour</h1>
            <div className="stack setup-tour">
              <div className="card row"><span className="option-icon"><Icon name="learn" size={26} /></span>
                <span><b>Short lessons</b><br /><span className="muted">Hear a word, type what it means, then practise it again.</span></span></div>
              <div className="card row"><span className="option-icon"><Icon name="bait" size={26} /></span>
                <span><b>Earn bait, play games</b><br /><span className="muted">Finish a lesson to earn bait for Fishing Boat Adventure.</span></span></div>
              <div className="card row"><span className="option-icon"><Icon name="flame" size={26} /></span>
                <span><b>Build a streak</b><br /><span className="muted">Practise a little every day and watch your streak grow.</span></span></div>
            </div>
          </>
        )}

        <div style={{ flex: 1 }} />
        <button className="btn btn-primary btn-block" disabled={!canContinue} onClick={next}>
          {step === STEPS - 1 ? "Start learning" : "Continue"}
        </button>
      </div>
    </div>
  );
}
