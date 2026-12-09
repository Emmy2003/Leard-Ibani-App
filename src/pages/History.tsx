import { HISTORY_IMAGES } from "../assets/history";
import { useState } from "react";
import data from "../data/history.json";

/* HISTORY: a sourced timeline of Bonny. Every entry names its source; add new entries in src/data/history.json. */
export default function History() {
  const [topic, setTopic] = useState("all");
  const list = data.timeline.filter((t) => topic === "all" || t.topic === topic);
  const src = Object.fromEntries(data.sources.map((s) => [s.id, s])) as Record<string, { title: string; url: string }>;
  return (
    <>
      <h1 className="display">History of Bonny</h1>
      <p className="muted">{data.note}</p>
      <div className="row" style={{ gap: 8, flexWrap: "wrap" }} role="tablist" aria-label="Topics">
        {data.topics.map((x) => (<button key={x.id} role="tab" aria-selected={topic === x.id} className={"chip" + (topic === x.id ? " on" : "")} onClick={() => setTopic(x.id)}>{x.label}</button>))}
      </div>
      <ol className="timeline">
        {list.map((t) => (
          <li key={t.title} className="card timeline-item">
            <span className="label">{t.when}</span>
            <b className="h3">{t.title}</b>
            {"image" in t && t.image && HISTORY_IMAGES[t.image] && (
              <figure className="hist-fig"><img src={HISTORY_IMAGES[t.image]} alt={t.title} loading="lazy" /><figcaption className="muted small">{"imageCredit" in t ? t.imageCredit : ""}</figcaption></figure>
            )}
            <span>{t.text}</span>
            {"link" in t && t.link && typeof t.link === "object" && (
              <a className="small" href={(t.link as { url: string }).url} target="_blank" rel="noreferrer">{(t.link as { label: string }).label}</a>
            )}
            <span className="muted small">Source: {t.source.split(", ").map((id, i) => (
              <span key={id}>{i ? ", " : ""}<a href={src[id].url} target="_blank" rel="noreferrer">{src[id].title}</a></span>
            ))}</span>
          </li>
        ))}
      </ol>
      <section className="card stack history-archive">
        <b className="h3">{data.archive.title}</b>
        <p>{data.archive.intro}</p>
        <p className="muted small">{data.archive.geography}</p>
        {data.archive.groups.map((group) => (
          <div className="stack history-archive-group" key={group.title}>
            <b>{group.title}</b>
            <ul className="history-archive-records">
              {group.records.map((record) => (
                <li key={record.url}>
                  <a href={record.url} target="_blank" rel="noreferrer">{record.title}</a>
                </li>
              ))}
            </ul>
          </div>
        ))}
        <span className="muted small">Archive source: <a href={src.H13.url} target="_blank" rel="noreferrer">{src.H13.title}</a>.</span>
      </section>
      <p className="muted small">{data.todo}</p>
      <section className="card stack">
        <b className="h3">Sources</b>
        {data.sources.map((s) => (
          <span key={s.id} className="muted small">{s.id}. <a href={s.url} target="_blank" rel="noreferrer">{s.title}</a>, {s.publisher}</span>
        ))}
        <span className="muted small">Text on this page is our own summary. Wikipedia text is shared under CC BY-SA 4.0.</span>
      </section>
    </>
  );
}
