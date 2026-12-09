import { Link } from "react-router-dom";
import Scene from "../components/Scene";
import Icon from "../components/Icon";
import SampleTag from "../components/SampleTag";
import { getStories, guestAllowsStory, useAppState } from "../api";

/* STORIES: the history of Bonny and Opobo, told in short illustrated reads with a quick quiz. */
export default function Stories() {
  const { storiesDone, storyBest, user } = useAppState();
  const list = getStories();
  return (
    <>
      <div className="row"><h1 className="display grow">Stories</h1><SampleTag /></div>
      <p className="muted">Read the history of the Bonny and Opobo people in short stories. Answer a quick quiz at the end to earn coins and keep your streak.</p>
      <div className="row">
        <Link to="/library" className="btn btn-secondary btn-sm">Browse the Ibani library</Link>
      </div>
      <div className="story-grid">
        {list.map((s, i) => {
          const done = storiesDone.includes(s.id);
          const needsAccount = !!user?.guest && !guestAllowsStory(s.id);
          return (
            <Link key={s.id} to={needsAccount ? "/signup" : `/stories/${s.id}`} className="card story-card">
              <div className="story-art"><Scene scene={s.scene} /></div>
              <div className="stack" style={{ gap: 6 }}>
                <span className="label">Story {i + 1} · {s.minutes} min</span>
                <b className="h3">{s.title}</b>
                <span className="muted">{s.summary}</span>
                <span className="row" style={{ gap: 6 }}>
                  {needsAccount ? <><Icon name="lock" size={16} /><span className="pill">Free account</span></> : done ? <><Icon name="check" size={16} /><span className="ok-text">Done · best {storyBest[s.id] ?? 0}%</span></> : <span className="pill">New</span>}
                </span>
              </div>
            </Link>
          );
        })}
      </div>
      {list.length === 0 && <p className="muted">No stories yet.</p>}
    </>
  );
}
