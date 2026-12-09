import { useState } from "react";
import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import SampleTag from "../components/SampleTag";
import { Video, getVideoCategories, getVideos, safeYoutubeId } from "../api";

export const thumb = (v: Video) => (safeYoutubeId(v.youtubeId) ? `https://i.ytimg.com/vi/${safeYoutubeId(v.youtubeId)}/hqdefault.jpg` : "");

export function VideoThumb({ v }: { v: Video }) {
  const [bad, setBad] = useState(false);
  const src = thumb(v);
  return (
    <div className="yt-thumb">
      {src && !bad ? <img src={src} alt="" loading="lazy" onError={() => setBad(true)} /> : <div className="yt-ph"><Icon name="videos" size={36} /></div>}
      {v.duration && <span className="yt-dur">{v.duration}</span>}
    </div>
  );
}

/* VIDEOS: YouTube-style grid. Videos are added by YouTube link or ID and play on our site. */
export default function Videos() {
  const cats = getVideoCategories();
  const [cat, setCat] = useState(cats[0] || "All");
  const [q, setQ] = useState("");
  const list = getVideos().filter((v) => (cat === "All" || v.category === cat) && v.title.toLowerCase().includes(q.trim().toLowerCase()));

  return (
    <>
      <div className="row"><h1 className="display grow">Videos</h1><SampleTag /></div>
      <div className="yt-search">
        <Icon name="search" size={20} />
        <input type="search" aria-label="Search videos" placeholder="Search videos" value={q} onChange={(e) => setQ(e.target.value)} />
      </div>
      <div className="yt-chips" role="group" aria-label="Categories">
        {cats.map((c) => <button key={c} className="yt-chip" aria-pressed={cat === c} onClick={() => setCat(c)}>{c}</button>)}
      </div>

      {list.length === 0 ? <p className="muted">No videos found.</p> : (
        <div className="yt-grid">
          {list.map((v) => (
            <Link key={v.id} to={`/videos/${v.id}`} className="yt-card">
              <VideoThumb v={v} />
              <div className="yt-meta">
                <span className="yt-avatar" aria-hidden="true">LI</span>
                <div className="grow">
                  <b className="yt-title">{v.title}</b>
                  <span className="muted">{v.channel}{v.views ? ` · ${v.views}` : ""}{v.published ? ` · ${v.published}` : ""}</span>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}

    </>
  );
}
