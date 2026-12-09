import { useEffect, useState } from "react";
import Scene from "./Scene";
import { getBackgrounds } from "../api";
import { BACKGROUND_FILES } from "../assets/backgrounds";

/** Bundled pictures first, then files served from the public root. An empty "src" means "draw a scene instead". */
const pictureUrl = (src: string) => {
  if (!src) return "";
  if (/^(https?:|data:)/.test(src)) return src;
  const filename = src.split("/").pop() || "";
  return BACKGROUND_FILES[filename] || `/${filename}`;
};

/*
  Rotating background for the welcome, sign up, log in and verify screens.
  Pictures come from content.json ("backgrounds"). Put photos in src/assets/backgrounds, list them in
  src/assets/backgrounds/index.ts and set each "src" to the file name. Until then a drawn scene is shown.
  A dark overlay keeps the form readable on any picture.
  Only the slide on show, the one before it (still fading out) and the one after it (loading ahead) are in the page.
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

  const n = slides.length;
  const near = (idx: number) => idx === i || idx === (i + 1) % n || idx === (i + n - 1) % n;

  return (
    <div className="bg-show" aria-hidden="true">
      {slides.map((s, idx) => {
        if (!near(idx)) return null;
        const url = pictureUrl(s.src);
        return (
          <div key={idx} className={"bg-slide" + (idx === i ? " on" : "")}>
            {url && !failed[idx] ? (
              <img src={url} alt="" decoding="async" loading={idx === 0 ? "eager" : "lazy"} onError={() => setFailed((f) => ({ ...f, [idx]: true }))} />
            ) : (
              <Scene scene={s.scene} />
            )}
          </div>
        );
      })}
      <div className="bg-overlay" />
    </div>
  );
}
