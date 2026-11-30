import { useEffect, useState } from "react";
import Scene from "./Scene";
import { getBackgrounds } from "../api";

/*
  Rotating background for the welcome, sign up, log in and verify screens.
  Pictures come from content.json ("backgrounds"). Put photos in /public/backgrounds
  and set each "src". Until then a drawn scene is shown. A dark overlay keeps the
  form readable on any picture.
*/
export default function BackgroundSlideshow({ interval = 6500 }: { interval?: number }) {
  const slides = getBackgrounds();
  const [i, setI] = useState(0);
  const [failed, setFailed] = useState<Record<number, boolean>>({});

  useEffect(() => {
    if (slides.length < 2) return;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const t = window.setInterval(() => setI((n) => (n + 1) % slides.length), interval);
    return () => window.clearInterval(t);
  }, [slides.length, interval]);

  return (
    <div className="bg-show" aria-hidden="true">
      {slides.map((s, idx) => (
        <div key={idx} className={"bg-slide" + (idx === i ? " on" : "")}>
          {s.src && !failed[idx] ? (
            <img src={s.src} alt="" onError={() => setFailed((f) => ({ ...f, [idx]: true }))} />
          ) : (
            <Scene scene={s.scene} />
          )}
        </div>
      ))}
      <div className="bg-overlay" />
    </div>
  );
}
