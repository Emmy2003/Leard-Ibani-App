import { useState } from "react";
import { Link } from "react-router-dom";
import dictionary from "../data/ibani-dictionary.json";

type DictionaryEntry = {
  id: string;
  headword: string;
  searchKey: string;
  partsOfSpeech: string[];
  glosses: string[];
};

const entries = dictionary.entries as DictionaryEntry[];
const normalize = (value: string) =>
  value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().trim();
const PAGE_SIZE = 100;

export default function Library() {
  const [query, setQuery] = useState("");
  const needle = normalize(query);
  const matches = needle
    ? entries.filter((entry) =>
        normalize(`${entry.searchKey} ${entry.headword} ${entry.glosses.join(" ")}`).includes(needle),
      )
    : entries;
  const visible = matches.slice(0, PAGE_SIZE);

  return (
    <div className="stack">
      <h1 className="display">Ibani library</h1>
      <p className="muted">
        Search dictionary headwords and English meanings. This vocabulary comes from the{" "}
        <a href="https://github.com/Tamuno-omi/Ibani-dictionary" target="_blank" rel="noreferrer">
          Ibani dictionary dataset
        </a>{" "}
        and has been reviewed by a fluent Ibani speaker. Entries flagged for review are excluded.
      </p>

      <label className="field">
        <span className="label">Search the library</span>
        <input
          type="search"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Search in Ibani or English"
          autoComplete="off"
        />
      </label>

      <p className="muted" aria-live="polite">
        {matches.length.toLocaleString()} {matches.length === 1 ? "entry" : "entries"}
        {matches.length > PAGE_SIZE && ` · Showing the first ${PAGE_SIZE}`}
      </p>

      {visible.length > 0 ? (
        <div className="stack">
          {visible.map((entry) => (
            <article key={entry.id} className="card row">
              <b className="grow">{entry.headword}</b>
              <span className="muted" style={{ textAlign: "right" }}>
                {entry.glosses.join("; ")}
                {entry.partsOfSpeech.length > 0 && (
                  <small style={{ display: "block" }}>{entry.partsOfSpeech.join(", ")}</small>
                )}
              </span>
            </article>
          ))}
        </div>
      ) : (
        <section className="card stack">
          <h2 className="h3">No matching words</h2>
          <p className="muted">Try another spelling or search in English.</p>
        </section>
      )}

      <Link to="/stories" className="btn btn-secondary">Back to stories</Link>
    </div>
  );
}
