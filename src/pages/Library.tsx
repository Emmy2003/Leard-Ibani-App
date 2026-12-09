import { useDeferredValue, useMemo, useState } from "react";
import Icon from "../components/Icon";
import SampleTag from "../components/SampleTag";
import dictionary from "../data/ibani-dictionary.json";
import { Word, getUnlockedWords, useAppState } from "../api";
import { speak } from "../lib/audio";

/*
  LIBRARY (the Ibani dictionary)
  Every row shows the Ibani word AND its English meaning together, with a Listen button.
  Words from your lessons are merged in so each word appears once; those carry recorded audio and a "Lesson" tag.
  Search works in both directions: type Ibani (accents optional) or English.
*/
type Entry = { id: string; ibani: string; english: string[]; kind: string; audio?: string; lesson?: boolean; key: string };
type Raw = { id: string; headword: string; partsOfSpeech: string[]; glosses: string[] };

const plain = (v: string) => v.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase().trim();
const exact = (v: string) => v.normalize("NFC").toLowerCase().trim();
const meanings = (english: string) => english.split(/[;/]/).map((m) => m.trim()).filter(Boolean);
const PAGE = 60;

function buildEntries(lessonWords: Word[]): Entry[] {
  const byHead = new Map<string, Entry>();
  for (const r of dictionary.entries as Raw[]) {
    const k = exact(r.headword);
    const have = byHead.get(k);
    if (have) {
      // same spelling listed twice: one row, all meanings
      for (const g of r.glosses) if (!have.english.includes(g)) have.english.push(g);
      continue;
    }
    byHead.set(k, { id: r.id, ibani: r.headword, english: [...r.glosses], kind: r.partsOfSpeech.join(", "), key: "" });
  }
  for (const w of lessonWords) {
    const k = exact(w.ibani);
    const e = byHead.get(k) ?? { id: "w-" + w.id, ibani: w.ibani, english: [], kind: "", key: "" };
    for (const m of meanings(w.english)) if (!e.english.some((x) => plain(x) === plain(m))) e.english.unshift(m);
    e.audio = w.audio || e.audio;
    e.lesson = true;
    byHead.set(k, e);
  }
  const list = [...byHead.values()];
  for (const e of list) e.key = plain(`${e.ibani} ${e.english.join(" ")}`);
  return list.sort((a, b) => plain(a.ibani).localeCompare(plain(b.ibani)) || a.ibani.localeCompare(b.ibani));
}

export default function Library() {
  // Subscribing re-reads the lesson words when new content arrives from the server; nothing is rebuilt while typing.
  const app = useAppState();
  const lessonWords = useMemo(() => getUnlockedWords(), [app]);
  const all = useMemo(() => buildEntries(lessonWords), [lessonWords]);
  const [query, setQuery] = useState("");
  const [lessonOnly, setLessonOnly] = useState(false);
  const [shown, setShown] = useState(PAGE);
  const needle = plain(useDeferredValue(query));

  const matches = useMemo(() => {
    const pool = lessonOnly ? all.filter((e) => e.lesson) : all;
    if (!needle) return pool;
    // Words that START with the search come first, then the rest.
    const starts: Entry[] = [], rest: Entry[] = [];
    for (const e of pool) {
      if (!e.key.includes(needle)) continue;
      (plain(e.ibani).startsWith(needle) || e.english.some((m) => plain(m).startsWith(needle)) ? starts : rest).push(e);
    }
    return [...starts, ...rest];
  }, [all, needle, lessonOnly]);

  const visible = matches.slice(0, shown);

  return (
    <div className="stack">
      <div className="row"><h1 className="display grow">Ibani library</h1><SampleTag sample={lessonWords.some((w) => w.sample)} /></div>
      <p className="muted">
        Every Ibani word with its English meaning. Search in Ibani or English. Source:{" "}
        <a href="https://github.com/Tamuno-omi/Ibani-dictionary" target="_blank" rel="noreferrer">Ibani dictionary dataset</a>,
        reviewed by a fluent Ibani speaker.
      </p>

      <label className="field">
        <span className="label">Search</span>
        <input type="search" value={query} onChange={(e) => { setQuery(e.target.value); setShown(PAGE); }}
          placeholder="Ibani or English, for example: water" autoComplete="off" />
      </label>

      <div className="row" style={{ flexWrap: "wrap" }}>
        <button type="button" className="btn btn-sm btn-secondary" aria-pressed={!lessonOnly} onClick={() => { setLessonOnly(false); setShown(PAGE); }}>All words</button>
        <button type="button" className="btn btn-sm btn-secondary" aria-pressed={lessonOnly} onClick={() => { setLessonOnly(true); setShown(PAGE); }}>From my lessons</button>
        <span className="muted grow" style={{ textAlign: "right" }} aria-live="polite">
          {matches.length.toLocaleString()} {matches.length === 1 ? "word" : "words"}
        </span>
      </div>

      {visible.length > 0 ? (
        <div className="stack" style={{ gap: 8 }}>
          {visible.map((e) => (
            <article key={e.id} className="card row" style={{ gap: 12, alignItems: "flex-start" }}>
              <button type="button" className="icon-btn" aria-label={`Listen to ${e.ibani}`} onClick={() => speak(e.ibani, e.audio)}>
                <Icon name="sound" size={20} />
              </button>
              <div className="grow stack" style={{ gap: 2 }}>
                <b className="h3">{e.ibani}</b>
                <span>{e.english.join("; ")}</span>
              </div>
              <span style={{ textAlign: "right" }} className="muted">
                {e.lesson && <span className="pill">Lesson</span>}
                {e.kind && <small style={{ display: "block" }}>{e.kind}</small>}
              </span>
            </article>
          ))}
          {matches.length > shown && (
            <button type="button" className="btn btn-secondary" onClick={() => setShown((n) => n + PAGE)}>
              Show more ({(matches.length - shown).toLocaleString()} left)
            </button>
          )}
        </div>
      ) : (
        <section className="card stack">
          <h2 className="h3">No matching words</h2>
          <p className="muted">Try another spelling, or search in English.</p>
        </section>
      )}
    </div>
  );
}
