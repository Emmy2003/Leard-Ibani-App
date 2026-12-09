import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import { finishGame, getPracticeWords, getSpecialChars, markWord } from "../api";
import { Grade, firstAnswer, gradeAnswer, isRight } from "../lib/grade";
import { speak } from "../lib/audio";

/*
  SPELL IT
  Hear an Ibani word, see what it means, then type it in Ibani. This is the only game that practises writing
  the language, tone marks and special letters included. Accents you leave out still count (with a spelling note).
  8 words. Right = 12 points, right but accents differ = 8, one letter off = 3 and another try is not given.
*/
const N = 8;
const POINTS: Record<Grade, number> = { correct: 12, almost: 8, close: 3, wrong: 0 };

export default function SpellGame() {
  const [round, setRound] = useState(0);
  const words = useMemo(() => getPracticeWords().slice(0, N), [round]);
  const [i, setI] = useState(0);
  const [text, setText] = useState("");
  const [grade, setGrade] = useState<Grade | null>(null);
  const [score, setScore] = useState(0);
  const [right, setRight] = useState(0);
  const [missed, setMissed] = useState<[string, string][]>([]);
  const [result, setResult] = useState<{ coins: number } | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const w = words[i];

  useEffect(() => {
    if (w && !grade) speak(w.ibani, w.audio);
    input.current?.focus();
  }, [i, round]);

  if (!w)
    return (
      <div className="card stack" style={{ maxWidth: 520 }}>
        <h1 className="h2">No words to play with yet</h1>
        <Link to="/games" className="btn btn-primary">Back to games</Link>
      </div>
    );

  function check(e?: FormEvent) {
    e?.preventDefault();
    if (grade || !text.trim()) return;
    const g = gradeAnswer(text, w.ibani);
    setGrade(g);
    setScore((s) => s + POINTS[g]);
    markWord(w.id, isRight(g));
    if (isRight(g)) setRight((r) => r + 1);
    else setMissed((m) => [...m, [w.ibani, firstAnswer(w.english)]]);
  }
  function next() {
    if (i + 1 >= words.length) return setResult({ coins: finishGame("spell", score).coins });
    setI(i + 1); setText(""); setGrade(null);
  }
  function again() { setRound((r) => r + 1); setI(0); setText(""); setGrade(null); setScore(0); setRight(0); setMissed([]); setResult(null); }

  if (result)
    return (
      <div className="card stack" style={{ maxWidth: 560 }}>
        <h1 className="h2">{right} of {words.length} spelled right</h1>
        <p className="muted">Score {score}, +{result.coins} coins.</p>
        {missed.length > 0 && (
          <>
            <p className="label">Words to review</p>
            <ul className="review">{missed.map(([a, b]) => <li key={a}><strong>{a}</strong><span>{b}</span></li>)}</ul>
          </>
        )}
        <div className="row"><button className="btn btn-primary" onClick={again}>Play again</button><Link to="/games" className="btn btn-secondary">More games</Link></div>
      </div>
    );

  return (
    <div className="stack" style={{ maxWidth: 560 }}>
      <div className="row"><Link to="/games" className="btn btn-ghost btn-sm">Back to games</Link><span className="grow" /><span className="pill">{i + 1} / {words.length}</span></div>
      <form className="card stack" onSubmit={check} style={{ gap: 14 }}>
        <h1 className="h2">Listen, then write it in Ibani</h1>
        <div className="row">
          <button type="button" className="btn btn-primary" onClick={() => speak(w.ibani, w.audio)}><Icon name="sound" size={20} /> Listen</button>
          <span className="display">{firstAnswer(w.english)}</span>
        </div>
        <input ref={input} aria-label="Type the Ibani word" value={text} disabled={!!grade} autoComplete="off" autoCapitalize="none" spellCheck={false}
          placeholder="Type the Ibani word" onChange={(e) => setText(e.target.value)} />
        {!grade && (
          <div className="chars" aria-label="Special letters">
            {getSpecialChars().map((c) => (
              <button key={c} type="button" className="btn btn-secondary btn-sm" onClick={() => { setText((t) => t + c); input.current?.focus(); }}>{c}</button>
            ))}
          </div>
        )}
        {grade && (
          <div className={"feedback " + (isRight(grade) ? "good" : "bad")} role="status">
            <b>
              {grade === "correct" && "Perfect!"}
              {grade === "almost" && "Right word! Check the accents."}
              {grade === "close" && "So close!"}
              {grade === "wrong" && "Not quite."}
            </b>
            {grade !== "correct" && <span> It is written: {w.ibani}</span>}
          </div>
        )}
        {!grade ? (
          <button className="btn btn-primary btn-block" disabled={!text.trim()}>Check</button>
        ) : (
          <button type="button" className="btn btn-primary btn-block" onClick={next} autoFocus>{i + 1 >= words.length ? "Finish" : "Continue"}</button>
        )}
      </form>
    </div>
  );
}
