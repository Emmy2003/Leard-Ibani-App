import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const LIB = path.join(ROOT, "ibani-library", "data");
const CONTENT = path.join(ROOT, "src", "data", "content.json");
const DICTIONARY = path.join(ROOT, "src", "data", "ibani-dictionary.json");
const BACKEND_SEED = path.join(ROOT, "backend", "app", "seed_content.json");
const LESSON_PACK = path.join(ROOT, "ibani-library", "teaching", "app_lesson_pack.json");
const AUDIO_OUT = path.join(ROOT, "public", "audio");
const PER_LESSON = 3;

function parseCsvLine(line) {
  const fields = [];
  let field = "";
  let quoted = false;
  for (let i = 0; i < line.length; i += 1) {
    const character = line[i];
    if (character === '"') {
      if (quoted && line[i + 1] === '"') {
        field += '"';
        i += 1;
      } else {
        quoted = !quoted;
      }
    } else if (character === "," && !quoted) {
      fields.push(field);
      field = "";
    } else {
      field += character;
    }
  }
  if (quoted) throw new Error("Unclosed quoted field in a library CSV row.");
  fields.push(field);
  return fields;
}

function readCsv(name) {
  const file = path.join(LIB, name);
  if (!existsSync(file)) return [];
  const lines = readFileSync(file, "utf8").split(/\r?\n/).filter((line) => line.length > 0);
  if (lines.length < 2) return [];
  const headers = parseCsvLine(lines[0]);
  return lines.slice(1).map((line) => {
    const values = parseCsvLine(line);
    return Object.fromEntries(headers.map((header, index) => [header, values[index] ?? ""]));
  });
}

function readJsonLines(file) {
  if (!existsSync(file)) throw new Error(`Dictionary source is missing: ${file}`);
  return readFileSync(file, "utf8")
    .split(/\r?\n/)
    .filter((line) => line.trim())
    .map((line) => JSON.parse(line));
}

function getGlosses(row) {
  const values = Array.isArray(row.glosses) ? row.glosses : [row.glosses];
  return values.map((value) => String(value ?? "").trim()).filter(Boolean);
}

function loadDictionary() {
  const dictionaryRows = readJsonLines(path.join(LIB, "lexicon.jsonl"));
  const grouped = new Map();
  const byId = new Map();
  for (const row of dictionaryRows) {
    if (String(row.quality ?? "").trim().toLowerCase() !== "ok") continue;
    const id = String(row.id ?? "").trim();
    const headword = String(row.headword ?? "").trim();
    const glosses = getGlosses(row);
    if (!id || !headword || glosses.length === 0) continue;

    byId.set(id, row);
    if (!grouped.has(headword)) {
      grouped.set(headword, {
        id,
        sourceIds: [id],
        headword,
        searchKey: String(row.search_key ?? headword).trim(),
        partsOfSpeech: [],
        glosses: [],
      });
    }
    const entry = grouped.get(headword);
    if (!entry.sourceIds.includes(id)) entry.sourceIds.push(id);
    const pos = String(row.pos_label ?? "").trim();
    if (pos && !entry.partsOfSpeech.includes(pos)) entry.partsOfSpeech.push(pos);
    for (const gloss of glosses) {
      if (!entry.glosses.includes(gloss)) entry.glosses.push(gloss);
    }
  }

  const entries = [...grouped.values()].sort(
    (a, b) => a.searchKey.localeCompare(b.searchKey) || a.headword.localeCompare(b.headword),
  );
  if (entries.length === 0) throw new Error("No quality=ok entries found in ibani-library/data/lexicon.jsonl.");
  return { entries, byId };
}

function loadLessonPack(dictionaryById) {
  if (!existsSync(LESSON_PACK)) throw new Error(`App lesson pack is missing: ${LESSON_PACK}`);
  const pack = JSON.parse(readFileSync(LESSON_PACK, "utf8"));
  const sourceId = String(pack.source_id ?? "").trim();
  const source = readCsv("sources.csv").find((row) => row.source_id === sourceId);
  if (!source || String(source.permission_status).trim().toLowerCase() !== "granted") {
    throw new Error(`Lesson pack source ${JSON.stringify(sourceId)} does not have granted permission.`);
  }
  const verifiedBy = String(pack.verified_by ?? "").trim();
  if (!verifiedBy) throw new Error("The app lesson pack must identify its fluent-speaker reviewer.");

  const byLevel = new Map();
  const seenIds = new Set();
  const overrides = pack.english_overrides ?? {};
  for (const unit of pack.units ?? []) {
    const levelId = String(unit.level_id ?? "").trim();
    const unitId = String(unit.unit_id ?? "").trim();
    const title = String(unit.title ?? "").trim();
    const dictionaryIds = unit.dictionary_ids ?? [];
    if (!levelId || !unitId || !title || dictionaryIds.length === 0) {
      throw new Error(`Invalid app lesson unit: ${JSON.stringify(unit)}`);
    }

    const lessons = [];
    for (let offset = 0; offset < dictionaryIds.length; offset += PER_LESSON) {
      const lessonNumber = Math.floor(offset / PER_LESSON) + 1;
      const lessonId = `${unitId}le${lessonNumber}`;
      const words = dictionaryIds.slice(offset, offset + PER_LESSON).map((dictionaryId, index) => {
        if (seenIds.has(dictionaryId)) throw new Error(`Repeated dictionary entry in lesson pack: ${dictionaryId}`);
        seenIds.add(dictionaryId);
        const row = dictionaryById.get(dictionaryId);
        if (!row) throw new Error(`App lesson entry is missing or flagged for review: ${dictionaryId}`);
        const glosses = getGlosses(row);
        return {
          id: `${lessonId}w${index + 1}`,
          dictionaryId,
          sourceId,
          ibani: String(row.headword).trim(),
          english: String(overrides[dictionaryId] ?? glosses.join("; ")).trim(),
          audio: "",
          sample: false,
        };
      });
      lessons.push({ id: lessonId, title: `Lesson ${lessonNumber}`, words });
    }

    if (!byLevel.has(levelId)) byLevel.set(levelId, []);
    byLevel.get(levelId).push({ id: unitId, title, lessons });
  }
  return { byLevel, metadata: { sourceId, verifiedBy } };
}

function isVerified(row) {
  return String(row.status ?? "").trim() === "verified" && Boolean(String(row.verified_by ?? "").trim());
}

function getLegacyItems() {
  const items = [];
  for (const row of readCsv("phrases/phrases.csv")) {
    if (isVerified(row)) {
      items.push([
        String(row.category ?? "").trim().toLowerCase().replace(/\b\w/g, (letter) => letter.toUpperCase()) || "Phrases",
        String(row.phrase_id ?? "").trim(),
        String(row.ibani ?? "").trim(),
        String(row.english ?? "").trim(),
        String(row.audio_id ?? "").trim(),
      ]);
    }
  }
  for (const row of readCsv("lexicon/lexicon.csv")) {
    if (isVerified(row)) {
      const pos = String(row.pos ?? "").trim().toLowerCase();
      items.push([
        pos ? `Words: ${pos}` : "Words",
        String(row.entry_id ?? "").trim(),
        String(row.ibani ?? "").trim(),
        String(row.english ?? "").trim(),
        "",
      ]);
    }
  }
  return items.filter((item) => item[1] && item[2] && item[3]);
}

function buildLegacyUnits(items, clips, firstUnitNumber) {
  const groups = new Map();
  for (const [unit, wordId, ibani, english, audioId] of items) {
    let audio = "";
    if (clips.has(audioId)) {
      const filePath = String(clips.get(audioId).file_path ?? "").replaceAll("\\", "/");
      const source = path.join(LIB, "audio", "clips", filePath.split("clips/").pop());
      if (existsSync(source)) {
        mkdirSync(AUDIO_OUT, { recursive: true });
        const extension = path.extname(source) || ".mp3";
        copyFileSync(source, path.join(AUDIO_OUT, `${wordId}${extension}`));
        audio = `/audio/${wordId}${extension}`;
      }
    }
    if (!groups.has(unit)) groups.set(unit, []);
    groups.get(unit).push({ id: wordId, ibani, english, audio, sample: false });
  }

  return [...groups.entries()].map(([title, words], offset) => {
    const unitNumber = firstUnitNumber + offset;
    const lessons = [];
    for (let start = 0; start < words.length; start += PER_LESSON) {
      const lessonNumber = Math.floor(start / PER_LESSON) + 1;
      const lessonId = `l1u${unitNumber}le${lessonNumber}`;
      lessons.push({
        id: lessonId,
        title: `Lesson ${lessonNumber}`,
        words: words.slice(start, start + PER_LESSON),
      });
    }
    return { id: `l1u${unitNumber}`, title, lessons };
  });
}

function main() {
  const { entries, byId } = loadDictionary();
  const { byLevel, metadata } = loadLessonPack(byId);
  writeFileSync(DICTIONARY, `${JSON.stringify({ ...metadata, entries }, null, 2)}\n`, "utf8");

  const consents = new Map(readCsv("consent/consents.csv").map((row) => [row.consent_id, row]));
  const clips = new Map();
  for (const row of readCsv("audio/audio_index.csv")) {
    const consent = consents.get(row.consent_id);
    const withdrawn = String(consent?.withdrawn ?? "").trim().toLowerCase();
    if (isVerified(row) && consent && !["1", "true", "yes"].includes(withdrawn)) {
      clips.set(row.audio_id, row);
    }
  }

  const legacyUnits = buildLegacyUnits(getLegacyItems(), clips, (byLevel.get("l1") ?? []).length + 1);
  if (legacyUnits.length) byLevel.set("l1", [...(byLevel.get("l1") ?? []), ...legacyUnits]);

  const content = JSON.parse(readFileSync(CONTENT, "utf8"));
  for (const level of content.levels) {
    const units = byLevel.get(level.id) ?? [];
    level.units = units;
    if (units.length) delete level.comingSoon;
    else level.comingSoon = true;
  }
  writeFileSync(CONTENT, `${JSON.stringify(content, null, 2)}\n`, "utf8");
  // The API ships its own copy so a fresh server (and the Docker image) starts with lessons in it.
  writeFileSync(BACKEND_SEED, `${JSON.stringify(content)}\n`, "utf8");

  const lessons = [...byLevel.values()].flatMap((units) => units.flatMap((unit) => unit.lessons));
  const words = lessons.flatMap((lesson) => lesson.words);
  console.log(
    `Built ${entries.length} dictionary entries and ${words.length} lesson words in ${lessons.length} lessons; ` +
      `${words.filter((word) => word.audio).length} with audio.`,
  );
}

main();
