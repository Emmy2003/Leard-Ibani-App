import { FormEvent, useMemo, useRef, useState, useEffect } from "react";
import { Link, useParams } from "react-router-dom";
import Icon from "../components/Icon";
import SampleTag from "../components/SampleTag";
import { LessonResult, Word, completeLesson, findLesson, markWord, getLessonStatus, getSpecialChars, getUnlockedWords, shuffle } from "../api";
import { Grade, firstAnswer, gradeAnswer, isRight, sameMeaning } from "../lib/grade";
import { speak } from "../lib/audio";

/*
  LESSON
  Part 1  hear / see the Ibani word and TYPE what it means (the meaning stays hidden).
  Part 2  follow-ups with the same words: meaning -> type the Ibani, then listen and pick.
  Pass mark is 60%. Typed answers are checked by lib/grade.ts.
*/
type Q =
  | { kind: "meaning"; word: Word }
  | { kind: "ibani"; word: Word }
  | { kind: "pick"; word: Word; options: Word[] };

function buildQuestions(words: Word[]): Q[] {
  const pool = getUnlockedWords();
  const part1: Q[] = shuffle(words).map((word) => ({ kind: "meaning", word }));
  const part2: Q[] = shuffle(
    words.flatMap<Q>((word) => {
      // Never offer a second word that means the same thing, or two answers would be right.
      const others = shuffle(pool.filter((w) => w.id !== word.id && !sameMeaning(w, word))).slice(0, 3);
      return [
        { kind: "ibani", word },
        { kind: "pick", word, options: shuffle([word, ...others]) },
      ];
    })
  );
  return [...part1, ...part2];
}

export default function Lesson() {
  const { id = "" } = useParams();
  const found = findLesson(id);
  const locked = !found || getLessonStatus(id) === "locked";
  const [round, setRound] = useState(0);
  const questions = useMemo(() => (found ? buildQuestions(found.lesson.words) : []), [id, round]);
  const [i, setI] = useState(0);
  const [correct, setCorrect] = useState(0);
  const [text, setText] = useState("");
  const [picked, setPicked] = useState("");
  const [grade, setGrade] = useState<Grade | null>(null);
  const [result, setResult] = useState<LessonResult | null>(null);
  const input = useRef<HTMLInputElement>(null);

  const q = questions[i];
  const part2Start = found ? found.lesson.words.length : 0;

  useEffect(() => {
    if (q && q.kind === "meaning" && !grade) speak(q.word.ibani, q.word.audio);
    input.current?.focus();
  }, [i]);

  if (found && getLessonStatus(id) === "members")
    return (
      <div className="card stack">
        <h1 className="h2">This lesson needs a free account</h1>
        <p className="muted">Guests can try the first unit. Create a free account to unlock every lesson and save your progress.</p>
        <div className="row"><Link to="/signup" className="btn btn-primary">Create free account</Link><Link to="/home" className="btn btn-secondary">Back</Link></div>
      </div>
    );
  if (!found || locked)
    return (
      <div className="card stack">
        <h1 className="h2">This lesson is locked</h1>
        <p className="muted">Finish the earlier lessons first.</p>
        <Link to="/home" className="btn btn-primary">Back to lessons</Link>
      </div>
    );

  function check(e?: FormEvent) {
    e?.preventDefault();
    if (grade || !q) return;
    let g: Grade;
    if (q.kind === "meaning") g = gradeAnswer(text, q.word.english);
    else if (q.kind === "ibani") g = gradeAnswer(text, q.word.ibani);
    else g = picked === q.word.id ? "correct" : "wrong";
    setGrade(g);
    markWord(q.word.id, isRight(g));
    if (isRight(g)) setCorrect((c) => c + 1);
  }

  function next() {
    if (i + 1 >= questions.length) {
      setResult(completeLesson(id, correct, questions.length));
      return;
    }
    setI(i + 1);
    setText("");
    setPicked("");
    setGrade(null);
  }

  function retry() {
    setRound((r) => r + 1);
    setI(0); setCorrect(0); setText(""); setPicked(""); setGrade(null); setResult(null);
  }

  if (result)
    return (
      <div className="card stack" style={{ textAlign: "center", alignItems: "center" }}>
        <span className="option-icon" style={{ width: 64, height: 64 }}><Icon name={result.passed ? "trophy" : "target"} size={34} /></span>
        <h1 className="display">{result.passed ? "Lesson complete" : "Nearly there"}</h1>
        <p className="h3">{Math.round(result.pct * 100)}% correct ({correct} of {questions.length})</p>
        {result.passed ? (
          <p className="muted">
            +{result.coins} coins{result.bait ? `, +${result.bait} bait` : ""}. Streak: {result.streak} {result.streak === 1 ? "day" : "days"}.
          </p>
        ) : (
          <p className="muted">You need 60% to pass. Listen to the words again and try once more.</p>
        )}
        <div className="row" style={{ flexWrap: "wrap", justifyContent: "center" }}>
          {result.passed ? <Link to="/home" className="btn btn-primary">Continue</Link> : <button className="btn btn-primary" onClick={retry}>Try again</button>}
          {!result.passed && <Link to="/home" className="btn btn-secondary">Back to lessons</Link>}
          {result.bait > 0 && <Link to="/games" className="btn btn-secondary">Play a game</Link>}
        </div>
      </div>
    );

  if (!q)
    return (
      <div className="card stack">
        <h1 className="h2">This lesson has no words yet</h1>
        <p className="muted">Check back soon.</p>
        <Link to="/home" className="btn btn-primary">Back to lessons</Link>
      </div>
    );

  const w = q.word;
  const answerShown = q.kind === "meaning" ? firstAnswer(w.english) : q.kind === "ibani" ? w.ibani : w.english;

  return (
    <div className="stack" style={{ maxWidth: 640 }}>
      <div className="ob-top">
        <Link to="/home" className="btn btn-ghost btn-sm" aria-label="Leave lesson"><Icon name="close" /></Link>
        <div className="progress grow" style={{ margin: "0 12px" }} aria-hidden="true"><i style={{ width: `${(i / questions.length) * 100}%` }} /></div>
        <SampleTag sample={found.lesson.words.some((word) => word.sample)} />
      </div>
      <span className="label">{i < part2Start ? "Part 1: hear it, say what it means" : "Part 2: practise it again"}</span>

      <form className="card stack" onSubmit={check} style={{ gap: 16 }}>
        {q.kind === "meaning" && (
          <>
            <h1 className="h2">What does this word mean?</h1>
            <div className="row">
              <button type="button" className="btn btn-primary" onClick={() => speak(w.ibani, w.audio)}><Icon name="sound" size={20} /> Listen</button>
              <span className="display">{w.ibani}</span>
            </div>
            <details>
              <summary className="link" style={{ cursor: "pointer" }}>Show meaning</summary>
              <p className="muted">{w.english}</p>
            </details>
          </>
        )}
        {q.kind === "ibani" && (
          <>
            <h1 className="h2">How do you say this in Ibani?</h1>
            <p className="display">{w.english}</p>
            <p className="muted">Hint: starts with “{w.ibani.charAt(0)}”, {w.ibani.length} letters.</p>
          </>
        )}
        {q.kind === "pick" && (
          <>
            <h1 className="h2">Listen and choose the meaning</h1>
            <button type="button" className="btn btn-primary" style={{ alignSelf: "flex-start" }} onClick={() => speak(w.ibani, w.audio)}><Icon name="sound" size={20} /> Listen</button>
            <div className="stack" role="radiogroup">
              {q.options.map((o) => (
                <button key={o.id} type="button" role="radio" aria-checked={picked === o.id} className="option" aria-pressed={picked === o.id}
                  disabled={!!grade} onClick={() => setPicked(o.id)}>
                  <b>{o.english}</b>
                </button>
              ))}
            </div>
          </>
        )}

        {q.kind !== "pick" && (
          <>
            <input ref={input} aria-label="Your answer" value={text} disabled={!!grade} autoComplete="off" autoCapitalize="none" spellCheck={false}
              placeholder={q.kind === "meaning" ? "Type the meaning in English" : "Type the Ibani word"} onChange={(e) => setText(e.target.value)} />
            {q.kind === "ibani" && !grade && (
              <div className="chars" aria-label="Special letters">
                {getSpecialChars().map((c) => (
                  <button key={c} type="button" className="btn btn-secondary btn-sm" onClick={() => { setText((t) => t + c); input.current?.focus(); }}>{c}</button>
                ))}
              </div>
            )}
          </>
        )}

        {grade && (
          <div className={"feedback " + (isRight(grade) ? "good" : "bad")} role="status">
            <b>
              {grade === "correct" && "Correct!"}
              {grade === "almost" && "Right! Check the spelling."}
              {grade === "close" && "So close!"}
              {grade === "wrong" && "Not quite."}
            </b>
            {(grade !== "correct") && <span> Answer: {answerShown}</span>}
          </div>
        )}

        {!grade ? (
          <button className="btn btn-primary btn-block" disabled={q.kind === "pick" ? !picked : !text.trim()}>Check</button>
        ) : (
          <button type="button" className="btn btn-primary btn-block" onClick={next} autoFocus>
            {i + 1 >= questions.length ? "Finish" : "Continue"}
          </button>
        )}
      </form>
    </div>
  );
}
