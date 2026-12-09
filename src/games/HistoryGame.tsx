import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import { finishGame, getStories, shuffle } from "../api";

/*
  BONNY HISTORY QUIZ
  Questions come straight from the quizzes at the end of the stories, so playing it is revision of what was read.
  3 lives, 20 seconds a question, a streak, and a speed bonus. Every missed question links back to its story.
*/
const SECONDS = 20;
const LIVES = 3;
const MAX_Q = 10;

type Q = { q: string; options: string[]; answer: number; storyId: string; storyTitle: string };

export default function HistoryGame() {
  const [round, setRound] = useState(0);
  const qs = useMemo<Q[]>(() => {
    const all = getStories().flatMap((s) => (s.quiz || []).map((q) => ({ ...q, storyId: s.id, storyTitle: s.title })));
    return shuffle(all).slice(0, MAX_Q).map((q) => {
      const order = shuffle(q.options.map((_, i) => i));
      return { ...q, options: order.map((i) => q.options[i]), answer: order.indexOf(q.answer) };
    });
  }, [round]);

  const [i, setI] = useState(0);
  const [picked, setPicked] = useState<number | null>(null);
  const [left, setLeft] = useState(SECONDS);
  const [lives, setLives] = useState(LIVES);
  const [streak, setStreak] = useState(0);
  const [score, setScore] = useState(0);
  const [right, setRight] = useState(0);
  const [missed, setMissed] = useState<Q[]>([]);
  const [result, setResult] = useState<{ coins: number } | null>(null);
  const q = qs[i];
  const answered = picked !== null;
  const timedOut = answered && picked === -1;

  // the clock for the current question
  const deadline = useRef(0);
  useEffect(() => {
    deadline.current = Date.now() + SECONDS * 1000;
    setLeft(SECONDS);
  }, [i, round]);
  useEffect(() => {
    if (!q || answered || result) return;
    const t = window.setInterval(() => {
      const s = Math.max(0, (deadline.current - Date.now()) / 1000);
      setLeft(s);
      if (s <= 0) choose(-1);
    }, 200);
    return () => window.clearInterval(t);
  }, [i, round, answered, result, q]);

  function choose(idx: number) {
    if (answered || !q) return;
    setPicked(idx);
    if (idx === q.answer) {
      const bonus = Math.ceil(left / 4); // up to 5 for answering fast
      setScore((s) => s + 10 + bonus + Math.min(streak, 5)); // a streak adds up to 5 more
      setStreak((n) => n + 1);
      setRight((n) => n + 1);
    } else {
      setStreak(0);
      setLives((l) => l - 1);
      setMissed((m) => [...m, q]);
    }
  }
  function next() {
    if (lives <= 0 || i + 1 >= qs.length) return setResult({ coins: finishGame("history", score).coins });
    setI(i + 1);
    setPicked(null);
  }
  function again() {
    setRound((r) => r + 1); setI(0); setPicked(null); setLives(LIVES); setStreak(0); setScore(0); setRight(0); setMissed([]); setResult(null);
  }

  if (!q)
    return (
      <div className="card stack" style={{ maxWidth: 520 }}>
        <h1 className="h2">Read a story first</h1>
        <p className="muted">The history quiz asks about the stories. Read one, then come back.</p>
        <Link to="/stories" className="btn btn-primary">Go to stories</Link>
      </div>
    );

  if (result) {
    const uniq = [...new Map(missed.map((m) => [m.storyId, m.storyTitle])).entries()];
    return (
      <div className="card stack" style={{ maxWidth: 560 }}>
        <h1 className="h2">{lives <= 0 ? "Out of lives" : "Quiz complete"}: {right} right</h1>
        <p className="muted">Score {score}, +{result.coins} coins.</p>
        {uniq.length > 0 && (
          <>
            <p className="label">Read these stories again</p>
            <ul className="review">{uniq.map(([id, title]) => <li key={id}><Link to={`/stories/${id}`} className="link">{title}</Link></li>)}</ul>
          </>
        )}
        <div className="row"><button className="btn btn-primary" onClick={again}>Play again</button><Link to="/games" className="btn btn-secondary">More games</Link></div>
      </div>
    );
  }

  return (
    <div className="stack" style={{ maxWidth: 600 }}>
      <div className="row">
        <Link to="/games" className="btn btn-ghost btn-sm">Back to games</Link>
        <span className="grow" />
        <span className="pill" aria-label={`${lives} lives left`}>{"♥".repeat(Math.max(0, lives)) || "–"}</span>
        <span className="pill">{i + 1} / {qs.length}</span>
        {streak >= 2 && <span className="pill">Streak {streak}</span>}
      </div>
      <div className="bar" aria-hidden="true" style={{ borderRadius: 4 }}><i style={{ transform: `scaleX(${answered ? 0 : left / SECONDS})` }} /></div>
      <div className="card stack">
        <span className="label">From “{q.storyTitle}”</span>
        <h1 className="h2">{q.q}</h1>
      </div>
      <div className="stack" role="radiogroup">
        {q.options.map((o, idx) => (
          <button key={idx} role="radio" aria-checked={picked === idx} disabled={answered}
            className={"option" + (answered && idx === q.answer ? " right" : picked === idx ? " wrongpick" : "")} onClick={() => choose(idx)}>
            <b>{o}</b>
          </button>
        ))}
      </div>
      {answered && (
        <div className={"feedback " + (picked === q.answer ? "good" : "bad")} role="status">
          <b>{picked === q.answer ? "Correct!" : timedOut ? "Time is up." : "Not quite."}</b>
          {picked !== q.answer && <span> Answer: {q.options[q.answer]}. </span>}
          <Link to={`/stories/${q.storyId}`} className="link"><Icon name="stories" size={16} /> Read the story</Link>
        </div>
      )}
      {answered && <button className="btn btn-primary btn-block" onClick={next} autoFocus>{lives <= 0 || i + 1 >= qs.length ? "Finish" : "Next question"}</button>}
    </div>
  );
}
