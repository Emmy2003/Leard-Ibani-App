import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import Logo from "../components/Logo";
import Icon from "../components/Icon";
import { getIntroCards } from "../api";
import { ONBOARDING_PHOTOS, STORY_SCENE_PHOTOS } from "../assets/photos";

/*
  STORY INTRO
  Learners meet the people before the language. Swipe, tap the arrows,
  or use the left and right arrow keys. Text lives in src/data/content.json.
*/
export default function StoryIntro() {
  const cards = getIntroCards();
  const nav = useNavigate();
  const [i, setI] = useState(0);
  const touchX = useRef<number | null>(null);
  const last = cards.length > 0 && i === cards.length - 1;

  const next = useCallback(() => {
    if (cards.length === 0) {
      nav("/signup");
      return;
    }
    if (i >= cards.length - 1) nav("/signup");
    else setI(i + 1);
  }, [i, cards.length, nav]);
  const prev = useCallback(() => setI((n) => Math.max(0, n - 1)), []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "ArrowRight") next();
      if (e.key === "ArrowLeft") prev();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [next, prev]);

  return (
    <div className="ob ob-story-intro">
      <div className="ob-inner">
        <div className="ob-top">
          <Logo size={34} />
          <Link to="/signup" className="btn btn-ghost btn-sm">
            Skip
          </Link>
        </div>

        <div
          className="story-viewport"
          onTouchStart={(e) => (touchX.current = e.touches[0].clientX)}
          onTouchEnd={(e) => {
            if (touchX.current === null) return;
            const dx = e.changedTouches[0].clientX - touchX.current;
            touchX.current = null;
            if (dx < -50) next();
            else if (dx > 50) prev();
          }}
        >
          <div className="story-track" style={{ transform: `translateX(-${i * 100}%)` }}>
            {cards.map((c, idx) => {
              const photo = c.image ? ONBOARDING_PHOTOS[c.image] : STORY_SCENE_PHOTOS[c.scene];
              return (
                <section key={c.id} className="story-card" aria-hidden={idx !== i} aria-label={`Story ${idx + 1} of ${cards.length}`}>
                  {photo && (
                    <img
                      className={"story-intro-photo" + (c.image === "royal" ? " portrait" : "")}
                      src={photo.src}
                      alt={photo.title}
                      decoding="async"
                    />
                  )}
                  <div className="stack" style={{ gap: 10 }}>
                    {c.kicker && <span className="label story-kicker">{c.kicker}</span>}
                    <h1 className="display">{c.headline}</h1>
                    <p className="muted" style={{ fontSize: 18, lineHeight: "28px" }}>
                      {c.text}
                    </p>
                  </div>
                </section>
              );
            })}
          </div>
        </div>

        <div className="dots" role="tablist" aria-label="Story progress">
          {cards.map((c, idx) => (
            <button
              key={c.id}
              className="dot"
              aria-label={`Go to story ${idx + 1}`}
              aria-current={idx === i}
              onClick={() => setI(idx)}
            />
          ))}
        </div>

        <div className="row">
          {i > 0 && (
            <button className="btn btn-secondary" onClick={prev} aria-label="Previous story">
              <Icon name="left" />
            </button>
          )}
          <button className="btn btn-primary grow" onClick={next}>
            {last ? cards[i]?.cta || "Continue" : "Next"}
            <Icon name="right" />
          </button>
        </div>
      </div>
    </div>
  );
}
