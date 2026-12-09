import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import Scene from "../components/Scene";
import Icon from "../components/Icon";
import SampleTag from "../components/SampleTag";
import { completeStory, getStories, getStory, guestAllowsStory, isGuest } from "../api";
import { STORY_SCENE_PHOTOS } from "../assets/photos";

/* STORY reader: pages, then a short quiz, then the result. */
export default function Story() {
  const { id = "" } = useParams();
  const story = getStory(id);
  const [page, setPage] = useState(0);
  const [qi, setQi] = useState(-1); // -1 = reading
  const [picked, setPicked] = useState<number | null>(null);
  const [correct, setCorrect] = useState(0);
  const [result, setResult] = useState<ReturnType<typeof completeStory> | null>(null);

  if (!story)
    return (<div className="card stack"><h1 className="h2">Story not found</h1><Link to="/stories" className="btn btn-primary">Back to stories</Link></div>);

  if (isGuest() && !guestAllowsStory(story.id))
    return (
      <div className="card stack">
        <h1 className="h2">This story needs a free account</h1>
        <p className="muted">Guests can read the first story. Create a free account to read them all.</p>
        <div className="row"><Link to="/signup" className="btn btn-primary">Create free account</Link><Link to="/stories" className="btn btn-secondary">Back</Link></div>
      </div>
    );
  const reading = qi < 0;
  const total = story.pages.length + story.quiz.length;
  const done = reading ? page : story.pages.length + qi;
  // The story after this one in the list. (Ids from the server are not numbered, so never do sums on them.)
  const all = getStories();
  const nextStory = all[all.findIndex((s) => s.id === story.id) + 1];

  function nextQuestion() {
    if (qi + 1 >= story!.quiz.length) setResult(completeStory(story!.id, correct, story!.quiz.length));
    else { setQi(qi + 1); setPicked(null); }
  }
  function again() { setPage(0); setQi(-1); setPicked(null); setCorrect(0); setResult(null); }

  if (result)
    return (
      <div className="card stack" style={{ textAlign: "center", alignItems: "center", maxWidth: 560 }}>
        <span className="option-icon" style={{ width: 64, height: 64 }}><Icon name={result.passed ? "trophy" : "target"} size={34} /></span>
        <h1 className="display">{result.passed ? "Story complete" : "Read it once more"}</h1>
        <p className="h3">{correct} of {story.quiz.length} right ({Math.round(result.pct * 100)}%)</p>
        <p className="muted">{result.passed ? `+${result.coins} coins. Streak: ${result.streak} ${result.streak === 1 ? "day" : "days"}.` : "You need at least half right. Read the story again and try the quiz."}</p>
        <div className="row" style={{ flexWrap: "wrap", justifyContent: "center" }}>
          {result.passed ? (nextStory ? <Link to={`/stories/${nextStory.id}`} className="btn btn-primary">Next story</Link> : <Link to="/stories" className="btn btn-primary">All stories</Link>) : <button className="btn btn-primary" onClick={again}>Read again</button>}
          <Link to="/stories" className="btn btn-secondary">All stories</Link>
        </div>
      </div>
    );

  const q = !reading ? story.quiz[qi] : null;
  const photo = STORY_SCENE_PHOTOS[story.scene];
  return (
    <div className="stack" style={{ maxWidth: 680 }}>
      <div className="ob-top">
        <Link to="/stories" className="btn btn-ghost btn-sm" aria-label="Leave story"><Icon name="close" /></Link>
        <div className="progress grow" style={{ margin: "0 12px" }} aria-hidden="true"><i style={{ width: `${(done / total) * 100}%` }} /></div>
        <SampleTag sample={!!story.sample} />
      </div>

      {reading ? (
        <article className="card stack" style={{ gap: 16 }}>
          <div className="story-art tall">
            {photo
              ? <img src={photo.src} alt={photo.title} />
              : <Scene scene={story.scene} />}
          </div>
          <span className="label">{story.title} · page {page + 1} of {story.pages.length}</span>
          <p className="story-text">{story.pages[page].text}</p>
          {page === story.pages.length - 1 && story.sources?.length ? (
            <p className="muted" style={{ fontSize: 14, lineHeight: 1.6 }}>
              Sources: {story.sources.map((source, i) => (
                <span key={source.url}>
                  {i > 0 && "; "}
                  <a href={source.url} target="_blank" rel="noopener noreferrer">{source.title}</a>
                </span>
              ))}
            </p>
          ) : null}
          <div className="row">
            <button className="btn btn-secondary" disabled={page === 0} onClick={() => setPage(page - 1)}><Icon name="left" /> Back</button>
            <span className="grow" />
            {page + 1 < story.pages.length
              ? <button className="btn btn-primary" onClick={() => setPage(page + 1)}>Next</button>
              : <button className="btn btn-primary" onClick={() => { setQi(0); setPicked(null); }}>Start quiz</button>}
          </div>
        </article>
      ) : (
        <div className="card stack" style={{ gap: 16 }}>
          <span className="label">Quiz · question {qi + 1} of {story.quiz.length}</span>
          <h1 className="h2">{q!.q}</h1>
          <div className="stack" role="radiogroup">
            {q!.options.map((o, i) => (
              <button key={i} role="radio" aria-checked={picked === i} disabled={picked !== null}
                className={"option" + (picked !== null && i === q!.answer ? " right" : picked === i ? " wrongpick" : "")}
                onClick={() => { setPicked(i); if (i === q!.answer) setCorrect((c) => c + 1); }}><b>{o}</b></button>
            ))}
          </div>
          {picked !== null && <button className="btn btn-primary btn-block" onClick={nextQuestion}>{qi + 1 >= story.quiz.length ? "Finish" : "Next question"}</button>}
        </div>
      )}
    </div>
  );
}
