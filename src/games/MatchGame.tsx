import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Word, finishGame, getPracticeWords, markWord, shuffle } from "../api";
import { speak } from "../lib/audio";
import { firstAnswer, uniqueByMeaning } from "../lib/grade";

/* WORD MATCH: pair each Ibani word with its meaning. Fewer misses = more points. */
type Card = { key: string; id: string; text: string; side: "ib" | "en"; word: Word };

export default function MatchGame() {
  const [round, setRound] = useState(0);
  const cards = useMemo<Card[]>(() => {
    // One word per meaning, so two cards never share the same English.
    const ws = uniqueByMeaning(getPracticeWords()).slice(0, 6); // weak words first
    return shuffle(ws.flatMap((w) => [
      { key: w.id + "i", id: w.id, text: w.ibani, side: "ib" as const, word: w },
      { key: w.id + "e", id: w.id, text: firstAnswer(w.english), side: "en" as const, word: w },
    ]));
  }, [round]);
  const [sel, setSel] = useState<Card | null>(null);
  const [done, setDone] = useState<string[]>([]);
  const [wrong, setWrong] = useState<string[]>([]);
  const [misses, setMisses] = useState(0);
  const [result, setResult] = useState<{ score: number; coins: number } | null>(null);
  const total = cards.length / 2;
  // A clock that runs until the last pair is matched; finishing fast earns a bonus.
  const [secs, setSecs] = useState(0);
  const started = useRef(false);
  useEffect(() => {
    if (result) return;
    const t = window.setInterval(() => started.current && setSecs((n) => n + 1), 1000);
    return () => window.clearInterval(t);
  }, [result, round]);

  function pick(c: Card) {
    if (done.includes(c.id) || wrong.length) return;
    started.current = true;
    if (c.side === "ib") speak(c.word.ibani, c.word.audio);
    if (!sel) return setSel(c);
    if (sel.key === c.key) return setSel(null);
    if (sel.side === c.side) return setSel(c);
    if (sel.id === c.id) {
      markWord(c.id, true);
      const nd = [...done, c.id];
      setDone(nd); setSel(null);
      if (nd.length === total) {
        const bonus = Math.max(0, Math.min(40, 60 - secs)); // up to 40 for finishing within 20 seconds
        const score = Math.max(20, total * 20 - misses * 5 + bonus);
        setResult({ score, coins: finishGame("match", score).coins });
      }
    } else {
      markWord(sel.id, false); markWord(c.id, false);
      setMisses((m) => m + 1); setWrong([sel.key, c.key]); setSel(null);
      window.setTimeout(() => setWrong([]), 600);
    }
  }
  function again() { setRound((r) => r + 1); setDone([]); setSel(null); setMisses(0); setResult(null); setSecs(0); started.current = false; }

  return (
    <div className="stack" style={{ maxWidth: 640 }}>
      <div className="row"><Link to="/games" className="btn btn-ghost btn-sm">Back to games</Link><span className="grow" /><span className="pill">{secs}s</span><span className="pill">Misses: {misses}</span></div>
      <h1 className="h2">Word Match</h1>
      <p className="muted">Tap an Ibani word, then tap its meaning.</p>
      <div className="match-grid">
        {cards.map((c) => (
          <button key={c.key} className={"match-card" + (done.includes(c.id) ? " done" : "") + (sel?.key === c.key ? " sel" : "") + (wrong.includes(c.key) ? " bad" : "")}
            disabled={done.includes(c.id)} aria-pressed={sel?.key === c.key} onClick={() => pick(c)}>{c.text}</button>
        ))}
      </div>
      {result && (
        <div className="card stack" role="status">
          <h2 className="h3">All matched!</h2>
          <p className="muted">Score {result.score} (time {secs}s, {misses} {misses === 1 ? "miss" : "misses"}), +{result.coins} coins.</p>
          <div className="row"><button className="btn btn-primary" onClick={again}>Play again</button><Link to="/games" className="btn btn-secondary">More games</Link></div>
        </div>
      )}
    </div>
  );
}
