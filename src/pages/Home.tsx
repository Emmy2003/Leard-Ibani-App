import { useEffect } from "react";
import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import Ring from "../components/Ring";
import SampleTag from "../components/SampleTag";
import StreakCard from "../components/StreakCard";
import {
  displayName,
  greeting,
  getLessonStatus,
  getLevels,
  getNextLesson,
  getWordOfTheDay,
  isLevelLocked,
  minutesTodayOf,
  setState,
  useAppState,
} from "../api";
import { speak } from "../lib/audio";

export default function Home() {
  const state = useAppState();
  const { user } = state;
  useEffect(() => {
    if (!state.welcomed) setState({ welcomed: true });
  }, []);
  const minutesToday = minutesTodayOf(state);
  const goal = user?.dailyMinutes || 10;
  const next = getNextLesson();
  const word = getWordOfTheDay();

  return (
    <>
      <div className="stack" style={{ gap: 4 }}>
        <h1 className="display">
          {`${greeting()}, ${displayName(user)}`}
        </h1>
        <p className="muted">Keep your streak going with one short lesson.</p>
      </div>

      <div className="home-grid">
        {/* Left column: continue and the learning path */}
        <div className="home-left">
          {next && (
            <div className="card hero-card card-raised stack home-a" style={{ gap: 12 }}>
              <span className="label" style={{ color: "#c5d3e6" }}>
                Continue learning
              </span>
              <div>
                <h2 className="h2">{next.unit.title}</h2>
                <p className="muted">
                  {next.level.title} · {next.lesson.title}
                </p>
              </div>
              <div>
                <Link to={`/lesson/${next.lesson.id}`} className="btn btn-primary">
                  Start lesson <Icon name="right" />
                </Link>
              </div>
            </div>
          )}

          <div className="stack home-b">
            <div className="row">
              <h2 className="h3 grow">Your learning path</h2>
              <SampleTag />
            </div>
            {getLevels().map((level) => {
              const locked = isLevelLocked(level);
              return (
                <div key={level.id} className="stack" style={{ gap: 10 }}>
                  <div className="row">
                    <span className="label grow">
                      Level {level.order} · {level.title}
                    </span>
                    {level.comingSoon ? (
                      <span className="pill">Coming soon</span>
                    ) : locked ? (
                      <span className="pill">Pass Level {level.order - 1} test</span>
                    ) : null}
                  </div>
                  {level.units.map((unit) => (
                    <div key={unit.id} className="unit">
                      <b>{unit.title}</b>
                      {unit.lessons.map((lesson) => {
                        const status = locked ? "locked" : getLessonStatus(lesson.id);
                        const needsAccount = status === "members";
                        const isLocked = status === "locked" || needsAccount;
                        return (
                          <Link
                            key={lesson.id}
                            to={needsAccount ? "/signup" : `/lesson/${lesson.id}`}
                            className="lesson-row"
                            aria-disabled={status === "locked"}
                            tabIndex={status === "locked" ? -1 : 0}
                          >
                            <span className={"status " + status}>
                              <Icon name={status === "done" ? "check" : isLocked ? "lock" : "target"} size={18} />
                            </span>
                            <span className="grow">
                              <b>{lesson.title}</b>
                              <br />
                              <span className="muted" style={{ fontSize: 14 }}>
                                {lesson.words.length} words
                              </span>
                            </span>
                            {status === "current" && <span className="pill">Up next</span>}
                            {needsAccount && <span className="pill">Free account</span>}
                          </Link>
                        );
                      })}
                    </div>
                  ))}
                </div>
              );
            })}
          </div>
        </div>

        {/* Right column on desktop: daily goal, streak, word of the day */}
        <div className="stack home-c">
          <div className="card hero-card row" style={{ gap: 16 }}>
            <Ring value={minutesToday} max={goal} size={88}>
              <span style={{ fontSize: 20 }}>{minutesToday}</span>
              <br />
              <span style={{ fontSize: 11, opacity: 0.8 }}>of {goal} min</span>
            </Ring>
            <div>
              <span className="label" style={{ color: "#c5d3e6" }}>
                Daily goal
              </span>
              <p style={{ fontWeight: 700 }}>
                {minutesToday >= goal ? "Goal reached" : `${goal - minutesToday} min to go`}
              </p>
            </div>
          </div>

          <StreakCard />

          <div className="card stack" style={{ gap: 10 }}>
            <div className="row">
              <span className="label grow">Word of the day</span>
              <SampleTag />
            </div>
            <p className="h2">{word.ibani}</p>
            <p className="muted">{word.english}</p>
            <div className="row" style={{ flexWrap: "wrap" }}>
              <button className="btn btn-secondary btn-sm" onClick={() => speak(word.ibani, word.audio)}>
                <Icon name="sound" size={18} /> Listen
              </button>
              <Link to="/word" className="btn btn-primary btn-sm">Practise it</Link>
            </div>
          </div>

          <Link to="/path" className="btn btn-secondary">
            Change what I am doing
          </Link>
        </div>
      </div>
    </>
  );
}
