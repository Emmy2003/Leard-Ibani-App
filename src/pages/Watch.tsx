import { Link, useParams } from "react-router-dom";
import Icon from "../components/Icon";
import { getVideo, getVideos, removeVideo, safeYoutubeId } from "../api";
import { VideoThumb } from "./Videos";

/* WATCH: plays the YouTube video inside our own page (youtube-nocookie embed). */
export default function Watch() {
  const { id = "" } = useParams();
  const v = getVideo(id);
  if (!v)
    return (<div className="card stack"><h1 className="h2">Video not found</h1><Link to="/videos" className="btn btn-primary">Back to videos</Link></div>);
  const next = getVideos().filter((x) => x.id !== v.id);
  return (
    <div className="watch">
      <div className="watch-main stack">
        <Link to="/videos" className="btn btn-ghost btn-sm" style={{ alignSelf: "flex-start" }}><Icon name="left" /> Videos</Link>
        <div className="player">
          {safeYoutubeId(v.youtubeId) ? (
            <iframe title={v.title} src={`https://www.youtube-nocookie.com/embed/${safeYoutubeId(v.youtubeId)}?rel=0&modestbranding=1`}
              allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowFullScreen referrerPolicy="strict-origin-when-cross-origin" />
          ) : (
            <div className="player-ph"><Icon name="videos" size={48} /><p>No YouTube ID yet</p><span className="muted">Add the video ID in content.json and it plays here.</span></div>
          )}
        </div>
        <h1 className="h2">{v.title}</h1>
        <div className="row" style={{ flexWrap: "wrap" }}>
          <span className="yt-avatar" aria-hidden="true">LI</span><b className="grow">{v.channel}</b>
          {v.custom && <button className="btn btn-secondary btn-sm" onClick={() => { removeVideo(v.id); history.back(); }}>Remove</button>}
        </div>
        <div className="card"><p className="muted">{[v.views, v.published].filter(Boolean).join(" · ")}</p><p>{v.description}</p></div>
      </div>
      <aside className="watch-side stack" aria-label="Up next">
        <h2 className="h3">Up next</h2>
        {next.map((x) => (
          <Link key={x.id} to={`/videos/${x.id}`} className="yt-side">
            <VideoThumb v={x} />
            <div><b className="yt-title">{x.title}</b><span className="muted">{x.channel}</span></div>
          </Link>
        ))}
      </aside>
    </div>
  );
}
