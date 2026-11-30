import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import Icon from "../components/Icon";
import SampleTag from "../components/SampleTag";
import { Video, addVideo, getVideoCategories, getVideos, safeYoutubeId, useAppState } from "../api";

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
  useAppState();
  const cats = getVideoCategories();
  const [cat, setCat] = useState(cats[0] || "All");
  const [q, setQ] = useState("");
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ title: "", url: "", category: cats[1] || "History" });
  const [err, setErr] = useState("");
  const { user } = useAppState();
  const list = getVideos().filter((v) => (cat === "All" || v.category === cat) && v.title.toLowerCase().includes(q.trim().toLowerCase()));

  function add(e: FormEvent) {
    e.preventDefault();
    try { addVideo(form); setForm({ ...form, title: "", url: "" }); setAdding(false); setErr(""); } catch (x) { setErr((x as Error).message); }
  }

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

      {!user?.guest && <div className="card stack">
        {adding ? (
          <form className="stack" onSubmit={add} noValidate>
            <h2 className="h3">Add a video from YouTube</h2>
            <p className="muted">Paste a YouTube link or the 11 character video ID. It will play here on our site. (Demo: saved on this device. The real app saves it through the admin and the backend.)</p>
            <div className="field"><label htmlFor="v-title">Title</label><input id="v-title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></div>
            <div className="field"><label htmlFor="v-url">YouTube link or ID</label><input id="v-url" value={form.url} onChange={(e) => setForm({ ...form, url: e.target.value })} placeholder="https://youtu.be/…" /></div>
            <div className="field"><label htmlFor="v-cat">Category</label>
              <select id="v-cat" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>{cats.filter((c) => c !== "All").map((c) => <option key={c}>{c}</option>)}</select></div>
            {err && <p className="error" role="alert">{err}</p>}
            <div className="row"><button className="btn btn-primary">Add video</button><button type="button" className="btn btn-ghost" onClick={() => setAdding(false)}>Cancel</button></div>
          </form>
        ) : (
          <div className="row" style={{ flexWrap: "wrap" }}>
            <span className="grow muted">Have a video? Add it with its YouTube link.</span>
            <button className="btn btn-secondary btn-sm" onClick={() => setAdding(true)}><Icon name="plus" size={18} /> Add video</button>
          </div>
        )}
      </div>}
    </>
  );
}
