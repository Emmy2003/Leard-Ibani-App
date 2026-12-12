import { useRef } from "react";
import { PHOTOS } from "../assets/photos";

/*
  PHOTO CAROUSEL
  A horizontally scrollable strip of photos and captions from Bonny Kingdom and Opobo life,
  with left/right buttons for anyone who'd rather tap than swipe. Shown on the Home screen.
*/
export default function PhotoCarousel() {
  const track = useRef<HTMLDivElement>(null);

  function scroll(dir: 1 | -1) {
    track.current?.scrollBy({ left: dir * 280, behavior: "smooth" });
  }

  return (
    <div className="card stack carousel-card" style={{ gap: 10 }}>
      <div className="row">
        <span className="label grow">Bonny Kingdom in pictures</span>
        <button type="button" className="btn btn-secondary btn-sm" aria-label="Scroll left" onClick={() => scroll(-1)}>‹</button>
        <button type="button" className="btn btn-secondary btn-sm" aria-label="Scroll right" onClick={() => scroll(1)}>›</button>
      </div>
      <div className="carousel-track" ref={track}>
        {PHOTOS.map((p, i) => (
          <figure className="carousel-item" key={i}>
            <img src={p.src} alt={p.title} loading="lazy" />
            <figcaption>
              <b>{p.title}</b>
              {p.caption && <span>{p.caption}</span>}
            </figcaption>
          </figure>
        ))}
      </div>
    </div>
  );
}
