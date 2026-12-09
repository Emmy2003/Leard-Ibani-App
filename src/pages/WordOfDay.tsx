import { useState } from "react";
import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import SampleTag from "../components/SampleTag";
import { getRelatedWords, getWordOfTheDay } from "../api";
import { firstAnswer, gradeAnswer, isRight } from "../lib/grade";
import { speak } from "../lib/audio";

/* Word of the day: listen, type the meaning (hidden until you try), then see related words. */
export default function WordOfDay() {
  const word = getWordOfTheDay();
  const related = getRelatedWords(word);
  const [guess, setGuess] = useState("");
  const [result, setResult] = useState<ReturnType<typeof gradeAnswer> | null>(null);
  const [revealed, setRevealed] = useState<Record<string, boolean>>({});

  return (
    <>
      <Link to="/home" className="btn btn-ghost btn-sm" style={{ alignSelf: "flex-start" }}><Icon name="left" /> Back</Link>
      <div className="row"><h1 className="display grow">Word of the day</h1><SampleTag sample={word.sample} /></div>

      <div className="card hero-card stack" style={{ alignItems: "center", textAlign: "center", gap: 14 }}>
        <p className="display">{word.ibani}</p>
        <button className="btn btn-primary" onClick={() => speak(word.ibani, word.audio)}>
          <Icon name="sound" size={20} /> Listen
        </button>
      </div>

      <form className="card stack" onSubmit={(e) => { e.preventDefault(); setResult(gradeAnswer(guess, word.english)); }}>
        <label htmlFor="meaning" className="h3">What does it mean?</label>
        <div className="row">
          <input id="meaning" className="grow" value={guess} onChange={(e) => { setGuess(e.target.value); setResult(null); }} placeholder="Type the meaning in English" autoComplete="off" />
          <button className="btn btn-primary" disabled={!guess.trim()}>Check</button>
        </div>
        {result && (
          <p role="status" className={isRight(result) ? "ok-text" : "error"}>
            {result === "correct" && "Correct!"}
            {result === "almost" && `Right. Spelling: ${firstAnswer(word.english)}`}
            {result === "close" && "Very close. Try again."}
            {result === "wrong" && `Not quite. It means “${firstAnswer(word.english)}”.`}
          </p>
        )}
      </form>

      {related.length > 0 && (
        <div className="stack">
          <h2 className="h3">Related words</h2>
          {related.map((w) => (
            <div key={w.id} className="card row">
              <button className="icon-btn" aria-label={`Listen to ${w.ibani}`} onClick={() => speak(w.ibani, w.audio)}><Icon name="sound" size={20} /></button>
              <b className="grow">{w.ibani}</b>
              {revealed[w.id] ? <span className="muted">{w.english}</span> :
                <button className="btn btn-secondary btn-sm" onClick={() => setRevealed((r) => ({ ...r, [w.id]: true }))}>Show meaning</button>}
            </div>
          ))}
        </div>
      )}
    </>
  );
}
