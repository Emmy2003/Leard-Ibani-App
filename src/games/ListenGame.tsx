import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import { Word, finishGame, getPracticeWords, getUnlockedWords, markWord, shuffle } from "../api";
import { speak } from "../lib/audio";
import { firstAnswer, sameMeaning, uniqueByMeaning } from "../lib/grade";

/* LISTEN & PICK: hear a word, choose the right meaning. 8 questions. */
const MAX = 8;
export default function ListenGame() {
  const [round, setRound] = useState(0);
  const qs = useMemo(() => {
    const pool = getUnlockedWords();
    // Different words each time, and never two options with the same meaning.
    return uniqueByMeaning(getPracticeWords()).slice(0, MAX).map((w) => ({
      w,
      options: shuffle([w, ...shuffle(pool.filter((x) => x.id !== w.id && !sameMeaning(x, w))).slice(0, 3)]) as Word[],
    }));
  }, [round]);
  const [i, setI] = useState(0);
  const [score, setScore] = useState(0);
  const [picked, setPicked] = useState("");
  const [result, setResult] = useState<{ score: number; coins: number } | null>(null);
  const N = qs.length;
  const q = qs[i];

  // Say the word as soon as each question appears.
  useEffect(() => { if (q) speak(q.w.ibani, q.w.audio); }, [i, round]);

  function choose(o: Word) {
    if (picked) return;
    setPicked(o.id);
    markWord(q.w.id, o.id === q.w.id);
    if (o.id === q.w.id) setScore((s) => s + 1);
  }
  function next() {
    if (i + 1 >= N) {
      const pts = (score) * 12;
      setResult({ score: pts, coins: finishGame("listen", pts).coins });
      return;
    }
    setI(i + 1); setPicked("");
  }
  function again() { setRound((r) => r + 1); setI(0); setScore(0); setPicked(""); setResult(null); }

  if (!q)
    return (
      <div className="card stack" style={{ maxWidth: 520 }}>
        <h1 className="h2">No words to play with yet</h1>
        <Link to="/games" className="btn btn-primary">Back to games</Link>
      </div>
    );

  if (result)
    return (
      <div className="card stack" style={{ maxWidth: 520 }}>
        <h1 className="h2">{score} of {N} right</h1>
        <p className="muted">Score {result.score}, +{result.coins} coins.</p>
        <div className="row"><button className="btn btn-primary" onClick={again}>Play again</button><Link to="/games" className="btn btn-secondary">More games</Link></div>
      </div>
    );

  return (
    <div className="stack" style={{ maxWidth: 560 }}>
      <div className="row"><Link to="/games" className="btn btn-ghost btn-sm">Back to games</Link><span className="pill">{i + 1} / {N}</span></div>
      <div className="card stack" style={{ alignItems: "center", textAlign: "center" }}>
        <h1 className="h2">Listen and pick the meaning</h1>
        <button className="btn btn-primary" onClick={() => speak(q.w.ibani, q.w.audio)}><Icon name="sound" size={20} /> Play word</button>
      </div>
      <div className="stack" role="radiogroup">
        {q.options.map((o) => (
          <button key={o.id} role="radio" aria-checked={picked === o.id} className={"option" + (picked && o.id === q.w.id ? " right" : picked === o.id ? " wrongpick" : "")} onClick={() => choose(o)} disabled={!!picked}>
            <b>{firstAnswer(o.english)}</b>
          </button>
        ))}
      </div>
      {picked && (
        <p role="status" className={picked === q.w.id ? "ok-text" : "error"}>
          <b>{q.w.ibani}</b> means “{firstAnswer(q.w.english)}”.
        </p>
      )}
      {picked && <button className="btn btn-primary btn-block" onClick={next}>{i + 1 >= N ? "Finish" : "Next"}</button>}
    </div>
  );
}
