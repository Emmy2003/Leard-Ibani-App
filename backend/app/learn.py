import hashlib
import json
import secrets
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .service import ApiError


SCHEMA = """
CREATE TABLE IF NOT EXISTS levels (
    id TEXT PRIMARY KEY,
    ord INTEGER NOT NULL,
    title TEXT NOT NULL,
    coming_soon INTEGER NOT NULL DEFAULT 0,
    is_live INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS units (
    id TEXT PRIMARY KEY,
    level_id TEXT NOT NULL,
    ord INTEGER NOT NULL,
    title TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS units_level ON units(level_id);

CREATE TABLE IF NOT EXISTS lessons (
    id TEXT PRIMARY KEY,
    unit_id TEXT NOT NULL,
    ord INTEGER NOT NULL,
    title TEXT NOT NULL,
    is_live INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS lessons_unit ON lessons(unit_id);

CREATE TABLE IF NOT EXISTS words (
    id TEXT PRIMARY KEY,
    lesson_id TEXT NOT NULL,
    ord INTEGER NOT NULL,
    ibani TEXT NOT NULL,
    english TEXT NOT NULL,
    audio TEXT NOT NULL DEFAULT '',
    sample INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS words_lesson ON words(lesson_id);

CREATE TABLE IF NOT EXISTS stories (
    id TEXT PRIMARY KEY,
    ord INTEGER NOT NULL,
    title TEXT NOT NULL,
    scene TEXT NOT NULL DEFAULT '',
    summary TEXT NOT NULL DEFAULT '',
    minutes INTEGER NOT NULL DEFAULT 3,
    sample INTEGER NOT NULL DEFAULT 0,
    pages TEXT NOT NULL DEFAULT '[]',
    quiz TEXT NOT NULL DEFAULT '[]',
    sources TEXT NOT NULL DEFAULT '[]',
    is_live INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS videos (
    id TEXT PRIMARY KEY,
    ord INTEGER NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '',
    channel TEXT NOT NULL DEFAULT 'Learn Ibani',
    youtube_id TEXT NOT NULL,
    duration TEXT NOT NULL DEFAULT '',
    views TEXT NOT NULL DEFAULT '',
    published_label TEXT NOT NULL DEFAULT '',
    description TEXT NOT NULL DEFAULT '',
    is_live INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS site_content (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audio_files (
    id TEXT PRIMARY KEY,
    word_id TEXT NOT NULL,
    storage_path TEXT NOT NULL,
    url TEXT NOT NULL,
    content_type TEXT NOT NULL,
    size INTEGER NOT NULL,
    uploaded_by BIGINT NOT NULL,
    created_at BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS audio_word ON audio_files(word_id);

CREATE TABLE IF NOT EXISTS user_stats (
    user_id BIGINT PRIMARY KEY,
    coins INTEGER NOT NULL DEFAULT 0,
    bait INTEGER NOT NULL DEFAULT 3,
    streak INTEGER NOT NULL DEFAULT 0,
    longest_streak INTEGER NOT NULL DEFAULT 0,
    last_active TEXT NOT NULL DEFAULT '',
    minutes_today INTEGER NOT NULL DEFAULT 0,
    minutes_date TEXT NOT NULL DEFAULT '',
    imported INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS activity_days (
    user_id BIGINT NOT NULL,
    day TEXT NOT NULL,
    PRIMARY KEY (user_id, day)
);

CREATE TABLE IF NOT EXISTS lesson_done (
    user_id BIGINT NOT NULL,
    lesson_id TEXT NOT NULL,
    best_pct INTEGER NOT NULL,
    done_at BIGINT NOT NULL,
    PRIMARY KEY (user_id, lesson_id)
);

CREATE TABLE IF NOT EXISTS words_learned (
    user_id BIGINT NOT NULL,
    word_id TEXT NOT NULL,
    PRIMARY KEY (user_id, word_id)
);

CREATE TABLE IF NOT EXISTS story_best (
    user_id BIGINT NOT NULL,
    story_id TEXT NOT NULL,
    best_pct INTEGER NOT NULL,
    passed INTEGER NOT NULL,
    PRIMARY KEY (user_id, story_id)
);

CREATE TABLE IF NOT EXISTS game_best (
    user_id BIGINT NOT NULL,
    game TEXT NOT NULL,
    best INTEGER NOT NULL,
    PRIMARY KEY (user_id, game)
);

CREATE TABLE IF NOT EXISTS favourites (
    user_id BIGINT NOT NULL,
    item_type TEXT NOT NULL,
    item_id TEXT NOT NULL,
    created_at BIGINT NOT NULL,
    PRIMARY KEY (user_id, item_type, item_id)
);
"""


# Streaks count calendar days where the learners live, not UTC days.
# Lagos is UTC+1 all year, so 11 pm to 1 am would otherwise land on the wrong day.
_zone = timezone(timedelta(hours=1))


def set_timezone(name: str):
    global _zone
    try:
        _zone = ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        _zone = timezone.utc


def create_tables(db):
    for statement in SCHEMA.split(";"):
        if statement.strip():
            db.execute(statement)


def new_id(prefix: str) -> str:
    return prefix + secrets.token_hex(6)


def flag(value) -> int:
    return 1 if value else 0


# ---------------------------------------------------------------------------
# Learning content
# ---------------------------------------------------------------------------

def seed_content(db, content: dict, replace: bool = False):
    bump_content()

    with db.tx():
        if replace:
            tables = (
                "words",
                "lessons",
                "units",
                "levels",
                "stories",
                "videos",
                "site_content",
            )
            for table in tables:
                db.execute(f"DELETE FROM {table}")

        for level_order, level in enumerate(content.get("levels", []), start=1):
            db.execute(
                """
                INSERT INTO levels (id, ord, title, coming_soon)
                VALUES (?, ?, ?, ?)
                ON CONFLICT DO NOTHING
                """,
                (
                    level["id"],
                    level.get("order", level_order),
                    level["title"],
                    flag(level.get("comingSoon")),
                ),
            )

            for unit_order, unit in enumerate(level.get("units", []), start=1):
                db.execute(
                    """
                    INSERT INTO units (id, level_id, ord, title)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT DO NOTHING
                    """,
                    (unit["id"], level["id"], unit_order, unit["title"]),
                )

                for lesson_order, lesson in enumerate(
                    unit.get("lessons", []), start=1
                ):
                    db.execute(
                        """
                        INSERT INTO lessons (id, unit_id, ord, title)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT DO NOTHING
                        """,
                        (
                            lesson["id"],
                            unit["id"],
                            lesson_order,
                            lesson["title"],
                        ),
                    )

                    for word_order, word in enumerate(
                        lesson.get("words", []), start=1
                    ):
                        db.execute(
                            """
                            INSERT INTO words (
                                id, lesson_id, ord, ibani, english, audio, sample
                            )
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                            ON CONFLICT DO NOTHING
                            """,
                            (
                                word["id"],
                                lesson["id"],
                                word_order,
                                word["ibani"],
                                word["english"],
                                word.get("audio") or "",
                                flag(word.get("sample")),
                            ),
                        )

        for story_order, story in enumerate(content.get("stories", []), start=1):
            db.execute(
                """
                INSERT INTO stories (
                    id, ord, title, scene, summary, minutes, sample,
                    pages, quiz, sources
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT DO NOTHING
                """,
                (
                    story["id"],
                    story_order,
                    story["title"],
                    story.get("scene", ""),
                    story.get("summary", ""),
                    int(story.get("minutes", 3)),
                    flag(story.get("sample")),
                    json.dumps(story.get("pages", [])),
                    json.dumps(story.get("quiz", [])),
                    json.dumps(story.get("sources", [])),
                ),
            )

        for video_order, video in enumerate(content.get("videos", []), start=1):
            db.execute(
                """
                INSERT INTO videos (
                    id, ord, title, category, channel, youtube_id, duration,
                    views, published_label, description
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT DO NOTHING
                """,
                (
                    video["id"],
                    video_order,
                    video["title"],
                    video.get("category", ""),
                    video.get("channel", "Learn Ibani"),
                    video["youtubeId"],
                    video.get("duration", ""),
                    video.get("views", ""),
                    video.get("published", ""),
                    video.get("description", ""),
                ),
            )

        for key, value in content.items():
            if key not in ("levels", "stories", "videos"):
                db.execute(
                    """
                    INSERT INTO site_content (key, value)
                    VALUES (?, ?)
                    ON CONFLICT DO NOTHING
                    """,
                    (key, json.dumps(value)),
                )


CONTENT_TTL = 60
_content_cache: dict = {}


def bump_content():
    """Call after any change to lessons, stories, videos or audio."""
    _content_cache.clear()


def get_content_json(db, full: bool) -> tuple[bytes, str]:
    """The /api/content answer as ready-made JSON plus its ETag.

    Content changes rarely and is read on every app start, so it is built once
    and reused for CONTENT_TTL seconds, or until an admin edit clears it.
    """
    cached = _content_cache.get(full)
    now = time.monotonic()

    if cached and now - cached[0] < CONTENT_TTL:
        return cached[1], cached[2]

    body = json.dumps(
        build_content(db, full), separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    etag = '"' + hashlib.sha1(body).hexdigest()[:20] + ('-f"' if full else '-g"')
    _content_cache[full] = (now, body, etag)
    return body, etag


def ensure_seeded(db, path: Path | None = None):
    """Seed empty databases and replace legacy synthetic placeholder words."""
    path = path or Path(__file__).with_name("seed_content.json")

    if not path.exists():
        return False

    has_levels = db.execute("SELECT 1 FROM levels LIMIT 1").fetchone() is not None
    has_placeholders = db.execute(
        "SELECT 1 FROM words WHERE ibani LIKE 'Ibani word %' OR english LIKE 'Meaning %' LIMIT 1"
    ).fetchone() is not None
    if has_levels and not has_placeholders:
        return False

    seed_content(
        db,
        json.loads(path.read_text(encoding="utf-8")),
        replace=has_placeholders,
    )
    return True


def build_content(db, full: bool) -> dict:
    result = {
        row["key"]: json.loads(row["value"])
        for row in db.execute("SELECT key, value FROM site_content").fetchall()
    }

    words_by_lesson = {}
    rows = db.execute("SELECT * FROM words ORDER BY ord").fetchall()

    for word in rows:
        words_by_lesson.setdefault(word["lesson_id"], []).append(
            {
                "id": word["id"],
                "ibani": word["ibani"],
                "english": word["english"],
                "audio": word["audio"],
                "sample": bool(word["sample"]),
            }
        )

    lessons_by_unit = {}
    rows = db.execute(
        "SELECT * FROM lessons WHERE is_live = 1 ORDER BY ord"
    ).fetchall()

    for lesson in rows:
        lessons_by_unit.setdefault(lesson["unit_id"], []).append(
            {
                "id": lesson["id"],
                "title": lesson["title"],
                "words": words_by_lesson.get(lesson["id"], []),
            }
        )

    units_by_level = {}
    rows = db.execute("SELECT * FROM units ORDER BY ord").fetchall()

    for unit in rows:
        units_by_level.setdefault(unit["level_id"], []).append(
            {
                "id": unit["id"],
                "title": unit["title"],
                "lessons": lessons_by_unit.get(unit["id"], []),
            }
        )

    levels = []
    rows = db.execute(
        "SELECT * FROM levels WHERE is_live = 1 ORDER BY ord"
    ).fetchall()

    for level in rows:
        levels.append(
            {
                "id": level["id"],
                "order": level["ord"],
                "title": level["title"],
                "units": units_by_level.get(level["id"], []),
                "comingSoon": bool(level["coming_soon"]),
            }
        )

    stories = []
    rows = db.execute(
        "SELECT * FROM stories WHERE is_live = 1 ORDER BY ord"
    ).fetchall()

    for story in rows:
        stories.append(
            {
                "id": story["id"],
                "title": story["title"],
                "scene": story["scene"],
                "summary": story["summary"],
                "minutes": story["minutes"],
                "sample": bool(story["sample"]),
                "pages": json.loads(story["pages"]),
                "quiz": json.loads(story["quiz"]),
                "sources": json.loads(story["sources"]),
            }
        )

    if not full:
        for level_index, level in enumerate(levels):
            for unit_index, unit in enumerate(level["units"]):
                if level_index == 0 and unit_index == 0:
                    continue

                for lesson in unit["lessons"]:
                    lesson["words"] = []

        for story in stories[1:]:
            story["pages"] = []
            story["quiz"] = []

    videos = []
    rows = db.execute(
        "SELECT * FROM videos WHERE is_live = 1 ORDER BY ord"
    ).fetchall()

    for video in rows:
        videos.append(
            {
                "id": video["id"],
                "title": video["title"],
                "category": video["category"],
                "channel": video["channel"],
                "youtubeId": video["youtube_id"],
                "duration": video["duration"],
                "views": video["views"],
                "published": video["published_label"],
                "description": video["description"],
            }
        )

    result.update(
        {
            "levels": levels,
            "stories": stories,
            "videos": videos,
        }
    )
    return result


def search_words(db, text: str, limit: int = 30) -> list:
    needle = text.strip().lower()[:60]
    needle = needle.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{needle}%"

    rows = db.execute(
        """
        SELECT w.id, w.ibani, w.english, w.audio, w.lesson_id
        FROM words AS w
        JOIN lessons AS l ON l.id = w.lesson_id
        WHERE l.is_live = 1
          AND (LOWER(w.ibani) LIKE ? ESCAPE '\\' OR LOWER(w.english) LIKE ? ESCAPE '\\')
        ORDER BY w.ibani
        LIMIT ?
        """,
        (pattern, pattern, limit),
    ).fetchall()

    return [
        {
            "id": row["id"],
            "ibani": row["ibani"],
            "english": row["english"],
            "audio": row["audio"],
            "lessonId": row["lesson_id"],
        }
        for row in rows
    ]


def get_word(db, word_id: str) -> dict:
    row = db.execute(
        """
        SELECT id, ibani, english, audio, lesson_id
        FROM words
        WHERE id = ?
        """,
        (word_id,),
    ).fetchone()

    if not row:
        raise ApiError(404, "not_found", "That word was not found.")

    return {
        "id": row["id"],
        "ibani": row["ibani"],
        "english": row["english"],
        "audio": row["audio"],
        "lessonId": row["lesson_id"],
    }


# ---------------------------------------------------------------------------
# User progress and learning activity
# ---------------------------------------------------------------------------

GAMES = ("fishing", "match", "listen", "spell", "history")


def today() -> str:
    return datetime.now(_zone).strftime("%Y-%m-%d")


def yesterday() -> str:
    return (
        datetime.now(_zone) - timedelta(days=1)
    ).strftime("%Y-%m-%d")


def get_stats(db, user_id: int):
    db.execute(
        """
        INSERT INTO user_stats (user_id)
        VALUES (?)
        ON CONFLICT DO NOTHING
        """,
        (user_id,),
    )
    return db.execute(
        "SELECT * FROM user_stats WHERE user_id = ?",
        (user_id,),
    ).fetchone()


def record_activity(db, user_id: int, minutes: int):
    stats = get_stats(db, user_id)
    streak = stats["streak"]
    last_active = stats["last_active"]
    extended = False

    if last_active != today():
        streak = streak + 1 if last_active == yesterday() else 1
        extended = True

        db.execute(
            """
            INSERT INTO activity_days (user_id, day)
            VALUES (?, ?)
            ON CONFLICT DO NOTHING
            """,
            (user_id, today()),
        )

    longest_streak = max(stats["longest_streak"], streak)
    minutes_today = (
        stats["minutes_today"] if stats["minutes_date"] == today() else 0
    ) + minutes

    db.execute(
        """
        UPDATE user_stats
        SET streak = ?,
            longest_streak = ?,
            last_active = ?,
            minutes_today = ?,
            minutes_date = ?
        WHERE user_id = ?
        """,
        (
            streak,
            longest_streak,
            today(),
            minutes_today,
            today(),
            user_id,
        ),
    )

    return streak, extended


def get_progress(db, user_id: int) -> dict:
    stats = get_stats(db, user_id)

    streak = (
        stats["streak"]
        if stats["last_active"] in (today(), yesterday())
        else 0
    )

    days = [
        row["day"]
        for row in db.execute(
            """
            SELECT day
            FROM activity_days
            WHERE user_id = ?
            ORDER BY day DESC
            LIMIT 60
            """,
            (user_id,),
        ).fetchall()
    ]

    completed_lessons = [
        row["lesson_id"]
        for row in db.execute(
            """
            SELECT lesson_id
            FROM lesson_done
            WHERE user_id = ?
            ORDER BY done_at
            """,
            (user_id,),
        ).fetchall()
    ]

    words_learned = [
        row["word_id"]
        for row in db.execute(
            "SELECT word_id FROM words_learned WHERE user_id = ?",
            (user_id,),
        ).fetchall()
    ]

    game_best = {
        row["game"]: row["best"]
        for row in db.execute(
            "SELECT game, best FROM game_best WHERE user_id = ?",
            (user_id,),
        ).fetchall()
    }

    stories_done = [
        row["story_id"]
        for row in db.execute(
            """
            SELECT story_id
            FROM story_best
            WHERE user_id = ? AND passed = 1
            """,
            (user_id,),
        ).fetchall()
    ]

    story_best = {
        row["story_id"]: row["best_pct"]
        for row in db.execute(
            "SELECT story_id, best_pct FROM story_best WHERE user_id = ?",
            (user_id,),
        ).fetchall()
    }

    return {
        "streak": streak,
        "longestStreak": stats["longest_streak"],
        "lastActiveDate": stats["last_active"] or None,
        "activeDays": sorted(days),
        "coins": stats["coins"],
        "bait": stats["bait"],
        "minutesToday": (
            stats["minutes_today"]
            if stats["minutes_date"] == today()
            else 0
        ),
        "minutesDate": stats["minutes_date"] or None,
        "completedLessons": completed_lessons,
        "wordsLearned": words_learned,
        "gameBest": game_best,
        "storiesDone": stories_done,
        "storyBest": story_best,
        "needsImport": not stats["imported"],
    }


def open_lesson_ids(db) -> list:
    rows = db.execute(
        """
        SELECT l.id
        FROM lessons AS l
        JOIN units AS u ON u.id = l.unit_id
        JOIN levels AS lv ON lv.id = u.level_id
        WHERE l.is_live = 1
          AND lv.is_live = 1
          AND lv.coming_soon = 0
          AND lv.ord = 1
        ORDER BY u.ord, l.ord
        """
    ).fetchall()

    return [row["id"] for row in rows]


def complete_lesson(
    db,
    user_id: int,
    lesson_id: str,
    correct: int,
    total: int,
) -> dict:
    if total < 1 or correct < 0 or correct > total:
        raise ApiError(422, "invalid_request", "Those scores are not valid.")

    with db.tx():
        open_ids = open_lesson_ids(db)

        if lesson_id not in open_ids:
            raise ApiError(404, "not_found", "That lesson was not found.")

        done = {
            row["lesson_id"]
            for row in db.execute(
                "SELECT lesson_id FROM lesson_done WHERE user_id = ?",
                (user_id,),
            ).fetchall()
        }

        first_open = next(
            (index for index, lesson in enumerate(open_ids) if lesson not in done),
            len(open_ids),
        )

        if open_ids.index(lesson_id) > first_open:
            raise ApiError(403, "locked", "Finish the earlier lessons first.")

        percentage = correct / total
        stats = get_stats(db, user_id)

        if percentage < 0.6:
            return {
                "passed": False,
                "pct": percentage,
                "coins": 0,
                "bait": 0,
                "streak": get_progress(db, user_id)["streak"],
                "extended": False,
                "newWords": 0,
            }

        first_completion = lesson_id not in done
        coins = 10 + int(percentage * 10 + 0.5) if first_completion else 3
        bait = 1 if first_completion else 0
        percent = int(percentage * 100)

        db.execute(
            """
            INSERT INTO lesson_done (user_id, lesson_id, best_pct, done_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (user_id, lesson_id)
            DO UPDATE SET best_pct = CASE
                WHEN excluded.best_pct > lesson_done.best_pct
                THEN excluded.best_pct
                ELSE lesson_done.best_pct
            END
            """,
            (user_id, lesson_id, percent, int(time.time())),
        )

        known_words = {
            row["word_id"]
            for row in db.execute(
                "SELECT word_id FROM words_learned WHERE user_id = ?",
                (user_id,),
            ).fetchall()
        }

        fresh_words = [
            row["id"]
            for row in db.execute(
                "SELECT id FROM words WHERE lesson_id = ?",
                (lesson_id,),
            ).fetchall()
            if row["id"] not in known_words
        ]

        for word_id in fresh_words:
            db.execute(
                """
                INSERT INTO words_learned (user_id, word_id)
                VALUES (?, ?)
                ON CONFLICT DO NOTHING
                """,
                (user_id, word_id),
            )

        db.execute(
            """
            UPDATE user_stats
            SET coins = ?, bait = ?
            WHERE user_id = ?
            """,
            (stats["coins"] + coins, stats["bait"] + bait, user_id),
        )

        streak, extended = record_activity(db, user_id, 3)

        return {
            "passed": True,
            "pct": percentage,
            "coins": coins,
            "bait": bait,
            "streak": streak,
            "extended": extended,
            "newWords": len(fresh_words),
        }


def complete_story(
    db,
    user_id: int,
    story_id: str,
    correct,
    total,
    answers,
) -> dict:
    story = db.execute(
        "SELECT quiz FROM stories WHERE id = ? AND is_live = 1",
        (story_id,),
    ).fetchone()

    if not story:
        raise ApiError(404, "not_found", "That story was not found.")

    quiz = json.loads(story["quiz"])

    if answers is not None:
        if len(answers) != len(quiz):
            raise ApiError(422, "invalid_request", "Those answers are not valid.")

        correct = sum(
            1
            for given, question in zip(answers, quiz)
            if given == question["answer"]
        )
        total = len(quiz)

    elif (
        correct is None
        or total is None
        or total != len(quiz)
        or correct < 0
        or correct > total
    ):
        raise ApiError(422, "invalid_request", "Those scores are not valid.")

    percentage = correct / total if total else 1
    passed = percentage >= 0.5

    with db.tx():
        stats = get_stats(db, user_id)

        old = db.execute(
            """
            SELECT best_pct, passed
            FROM story_best
            WHERE user_id = ? AND story_id = ?
            """,
            (user_id, story_id),
        ).fetchone()

        first_completion = passed and not (old and old["passed"])
        coins = (15 if first_completion else 3) if passed else 0
        percent = int(percentage * 100 + 0.5)
        best = max(percent, old["best_pct"] if old else 0)

        db.execute(
            """
            INSERT INTO story_best (user_id, story_id, best_pct, passed)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (user_id, story_id)
            DO UPDATE SET
                best_pct = excluded.best_pct,
                passed = excluded.passed
            """,
            (
                user_id,
                story_id,
                best,
                flag(passed or (old and old["passed"])),
            ),
        )

        db.execute(
            "UPDATE user_stats SET coins = ? WHERE user_id = ?",
            (stats["coins"] + coins, user_id),
        )

        streak, _ = record_activity(db, user_id, 3)

    return {
        "passed": passed,
        "pct": percentage,
        "coins": coins,
        "streak": streak,
        "first": first_completion,
    }


def finish_game(db, user_id: int, game: str, score: int) -> dict:
    if game not in GAMES:
        raise ApiError(422, "invalid_request", "Unknown game.")

    coins = score // 25

    with db.tx():
        stats = get_stats(db, user_id)

        old = db.execute(
            "SELECT best FROM game_best WHERE user_id = ? AND game = ?",
            (user_id, game),
        ).fetchone()

        previous = old["best"] if old else 0

        db.execute(
            """
            INSERT INTO game_best (user_id, game, best)
            VALUES (?, ?, ?)
            ON CONFLICT (user_id, game)
            DO UPDATE SET best = excluded.best
            """,
            (user_id, game, max(previous, score)),
        )

        db.execute(
            "UPDATE user_stats SET coins = ? WHERE user_id = ?",
            (stats["coins"] + coins, user_id),
        )

        record_activity(db, user_id, 2)

    return {
        "coins": coins,
        "newBest": score > previous,
    }


def spend_bait(db, user_id: int, amount: int) -> dict:
    get_stats(db, user_id)

    cursor = db.execute(
        """
        UPDATE user_stats
        SET bait = bait - ?
        WHERE user_id = ? AND bait >= ?
        """,
        (amount, user_id, amount),
    )

    if cursor.rowcount < 1:
        raise ApiError(409, "no_bait", "You have no bait left.")

    return {"bait": get_stats(db, user_id)["bait"]}


def import_local_progress(db, user_id: int, data: dict) -> dict:
    with db.tx():
        stats = get_stats(db, user_id)

        if stats["imported"]:
            return get_progress(db, user_id)

        open_ids = open_lesson_ids(db)

        for lesson_id in data.get("completedLessons", []):
            if lesson_id not in open_ids:
                continue

            db.execute(
                """
                INSERT INTO lesson_done (user_id, lesson_id, best_pct, done_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT DO NOTHING
                """,
                (user_id, lesson_id, 60, int(time.time())),
            )

            words = db.execute(
                "SELECT id FROM words WHERE lesson_id = ?",
                (lesson_id,),
            ).fetchall()

            for word in words:
                db.execute(
                    """
                    INSERT INTO words_learned (user_id, word_id)
                    VALUES (?, ?)
                    ON CONFLICT DO NOTHING
                    """,
                    (user_id, word["id"]),
                )

        for story_id in data.get("storiesDone", []):
            story_exists = db.execute(
                "SELECT 1 FROM stories WHERE id = ?",
                (story_id,),
            ).fetchone()

            if story_exists:
                db.execute(
                    """
                    INSERT INTO story_best (user_id, story_id, best_pct, passed)
                    VALUES (?, ?, ?, 1)
                    ON CONFLICT DO NOTHING
                    """,
                    (user_id, story_id, 50),
                )

        for game, best in data.get("gameBest", {}).items():
            if game not in GAMES:
                continue

            db.execute(
                """
                INSERT INTO game_best (user_id, game, best)
                VALUES (?, ?, ?)
                ON CONFLICT DO NOTHING
                """,
                (user_id, game, min(max(int(best), 0), 5000)),
            )

        last_active = data.get("lastActiveDate") or ""
        streak = (
            min(max(int(data.get("streak", 0)), 0), 365)
            if last_active in (today(), yesterday())
            else 0
        )

        db.execute(
            """
            UPDATE user_stats
            SET coins = ?,
                bait = ?,
                streak = ?,
                longest_streak = ?,
                last_active = ?,
                imported = 1
            WHERE user_id = ?
            """,
            (
                min(max(int(data.get("coins", 0)), 0), 500),
                min(max(int(data.get("bait", 3)), 0), 10),
                streak,
                min(max(int(data.get("longestStreak", 0)), streak), 365),
                last_active if streak else "",
                user_id,
            ),
        )

    return get_progress(db, user_id)


# ---------------------------------------------------------------------------
# Favourites and progress export
# ---------------------------------------------------------------------------

FAVOURITE_TABLES = {
    "word": "words",
    "lesson": "lessons",
    "story": "stories",
    "video": "videos",
}


def list_favourites(db, user_id: int) -> list:
    rows = db.execute(
        """
        SELECT item_type, item_id
        FROM favourites
        WHERE user_id = ?
        ORDER BY created_at DESC
        """,
        (user_id,),
    ).fetchall()

    return [
        {
            "type": row["item_type"],
            "id": row["item_id"],
        }
        for row in rows
    ]


def add_favourite(db, user_id: int, item_type: str, item_id: str):
    table = FAVOURITE_TABLES.get(item_type)

    if not table or not db.execute(
        f"SELECT 1 FROM {table} WHERE id = ?",
        (item_id,),
    ).fetchone():
        raise ApiError(404, "not_found", "That item was not found.")

    db.execute(
        """
        INSERT INTO favourites (user_id, item_type, item_id, created_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT DO NOTHING
        """,
        (user_id, item_type, item_id, int(time.time())),
    )


def remove_favourite(db, user_id: int, item_type: str, item_id: str):
    db.execute(
        """
        DELETE FROM favourites
        WHERE user_id = ? AND item_type = ? AND item_id = ?
        """,
        (user_id, item_type, item_id),
    )


def export_progress(db, user_id: int) -> dict:
    return {
        "progress": get_progress(db, user_id),
        "favourites": list_favourites(db, user_id),
    }


def reset_progress(db, user_id: int) -> dict:
    """Start the learner over. The account stays; coins, streak, lessons and scores go."""
    with db.tx():
        for table in ("activity_days", "lesson_done", "words_learned", "story_best", "game_best"):
            db.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
        get_stats(db, user_id)
        # imported stays 1 so old guest progress on the device is not brought back in
        db.execute(
            """
            UPDATE user_stats
            SET coins = 0, bait = 3, streak = 0, longest_streak = 0,
                last_active = '', minutes_today = 0, minutes_date = '', imported = 1
            WHERE user_id = ?
            """,
            (user_id,),
        )
    return get_progress(db, user_id)


def delete_user_data(db, user_id: int):
    tables = (
        "user_stats",
        "activity_days",
        "lesson_done",
        "words_learned",
        "story_best",
        "game_best",
        "favourites",
    )

    with db.tx():
        for table in tables:
            db.execute(
                f"DELETE FROM {table} WHERE user_id = ?",
                (user_id,),
            )


# ---------------------------------------------------------------------------
# Admin content management
# ---------------------------------------------------------------------------

RESOURCES = {
    "levels": {
        "prefix": "lv_",
        "fields": {
            "order": "ord",
            "title": "title",
            "comingSoon": "coming_soon",
            "live": "is_live",
        },
        "required": ["title"],
        "parent": None,
    },
    "units": {
        "prefix": "un_",
        "fields": {
            "order": "ord",
            "title": "title",
            "levelId": "level_id",
        },
        "required": ["title", "levelId"],
        "parent": ("levelId", "levels"),
    },
    "lessons": {
        "prefix": "ls_",
        "fields": {
            "order": "ord",
            "title": "title",
            "unitId": "unit_id",
            "live": "is_live",
        },
        "required": ["title", "unitId"],
        "parent": ("unitId", "units"),
    },
    "words": {
        "prefix": "wd_",
        "fields": {
            "order": "ord",
            "ibani": "ibani",
            "english": "english",
            "lessonId": "lesson_id",
            "sample": "sample",
        },
        "required": ["ibani", "english", "lessonId"],
        "parent": ("lessonId", "lessons"),
    },
    "stories": {
        "prefix": "st_",
        "fields": {
            "order": "ord",
            "title": "title",
            "scene": "scene",
            "summary": "summary",
            "minutes": "minutes",
            "sample": "sample",
            "pages": "pages",
            "quiz": "quiz",
            "sources": "sources",
            "live": "is_live",
        },
        "required": ["title"],
        "parent": None,
    },
    "videos": {
        "prefix": "vd_",
        "fields": {
            "order": "ord",
            "title": "title",
            "category": "category",
            "channel": "channel",
            "youtubeId": "youtube_id",
            "duration": "duration",
            "views": "views",
            "published": "published_label",
            "description": "description",
            "live": "is_live",
        },
        "required": ["title", "youtubeId"],
        "parent": None,
    },
}

JSON_FIELDS = ("pages", "quiz", "sources")
FLAG_FIELDS = ("comingSoon", "live", "sample")

CHILDREN = {
    "levels": [("units", "level_id")],
    "units": [("lessons", "unit_id")],
    "lessons": [("words", "lesson_id")],
}


def to_db(name: str, value):
    if name in JSON_FIELDS:
        return json.dumps(value)

    if name in FLAG_FIELDS:
        return flag(value)

    return value


def check_parent(db, spec: dict, data: dict):
    if not spec["parent"]:
        return

    field, table = spec["parent"]

    if field not in data:
        return

    parent_exists = db.execute(
        f"SELECT 1 FROM {table} WHERE id = ?",
        (data[field],),
    ).fetchone()

    if not parent_exists:
        raise ApiError(404, "not_found", "The parent item was not found.")


def create_item(db, resource: str, data: dict) -> dict:
    spec = RESOURCES[resource]
    missing = [
        field
        for field in spec["required"]
        if field not in data
    ]

    if missing:
        raise ApiError(
            422,
            "invalid_request",
            "Missing: " + ", ".join(missing),
        )

    check_parent(db, spec, data)

    item_id = new_id(spec["prefix"])
    columns = ["id"]
    values = [item_id]

    for field, column in spec["fields"].items():
        if field not in data:
            continue

        columns.append(column)
        values.append(to_db(field, data[field]))

    if "order" not in data:
        next_order = db.execute(
            f"SELECT COALESCE(MAX(ord), 0) + 1 AS n FROM {resource}"
        ).fetchone()["n"]

        columns.append("ord")
        values.append(next_order)

    placeholders = ", ".join("?" for _ in columns)
    column_names = ", ".join(columns)

    db.execute(
        f"INSERT INTO {resource} ({column_names}) VALUES ({placeholders})",
        tuple(values),
    )

    bump_content()
    return {"id": item_id}


def update_item(db, resource: str, item_id: str, data: dict) -> dict:
    spec = RESOURCES[resource]

    item_exists = db.execute(
        f"SELECT 1 FROM {resource} WHERE id = ?",
        (item_id,),
    ).fetchone()

    if not item_exists:
        raise ApiError(404, "not_found", "That item was not found.")

    check_parent(db, spec, data)

    updates = []
    values = []

    for field, column in spec["fields"].items():
        if field not in data:
            continue

        updates.append(f"{column} = ?")
        values.append(to_db(field, data[field]))

    if updates:
        values.append(item_id)

        db.execute(
            f"UPDATE {resource} SET {', '.join(updates)} WHERE id = ?",
            tuple(values),
        )

    bump_content()
    return {"id": item_id}


def delete_item(db, resource: str, item_id: str):
    item_exists = db.execute(
        f"SELECT 1 FROM {resource} WHERE id = ?",
        (item_id,),
    ).fetchone()

    if not item_exists:
        raise ApiError(404, "not_found", "That item was not found.")

    with db.tx():
        remove_row(db, resource, item_id)

    bump_content()


def remove_row(db, table: str, row_id: str):
    for child_table, column in CHILDREN.get(table, []):
        children = db.execute(
            f"SELECT id FROM {child_table} WHERE {column} = ?",
            (row_id,),
        ).fetchall()

        for child in children:
            remove_row(db, child_table, child["id"])

    if table == "words":
        db.execute(
            "DELETE FROM audio_files WHERE word_id = ?",
            (row_id,),
        )

    db.execute(
        "DELETE FROM favourites WHERE item_id = ?",
        (row_id,),
    )

    db.execute(
        f"DELETE FROM {table} WHERE id = ?",
        (row_id,),
    )


def list_users(db) -> list:
    rows = db.execute(
        """
        SELECT id, email, name, verified, created_at
        FROM users
        ORDER BY id DESC
        LIMIT 500
        """
    ).fetchall()

    return [
        {
            "id": row["id"],
            "email": row["email"],
            "name": row["name"],
            "verified": bool(row["verified"]),
            "createdAt": row["created_at"],
        }
        for row in rows
    ]


def list_reports(db) -> list:
    rows = db.execute(
        """
        SELECT id, user_id, page, message, created_at
        FROM reports
        ORDER BY id DESC
        LIMIT 200
        """
    ).fetchall()

    return [
        {
            "id": row["id"],
            "userId": row["user_id"],
            "page": row["page"],
            "message": row["message"],
            "createdAt": row["created_at"],
        }
        for row in rows
    ]


# ---------------------------------------------------------------------------
# Audio uploads
# ---------------------------------------------------------------------------

AUDIO_TYPES = {
    "audio/mpeg": "mp3",
    "audio/mp4": "m4a",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/ogg": "ogg",
    "audio/webm": "webm",
}


def upload_to_supabase(
    settings,
    path: str,
    data: bytes,
    content_type: str,
) -> str:
    key = settings.supabase_service_key
    request = urllib.request.Request(
        (
            f"{settings.supabase_url}/storage/v1/object/"
            f"{settings.supabase_bucket}/{path}"
        ),
        data=data,
        method="POST",
        headers={
            "Authorization": f"Bearer {key}",
            "apikey": key,
            "Content-Type": content_type,
        },
    )

    try:
        with urllib.request.urlopen(request, timeout=30):
            pass
    except (urllib.error.URLError, OSError):
        raise ApiError(
            502,
            "storage_failed",
            "Could not save the audio. Please try again.",
        )

    return (
        f"{settings.supabase_url}/storage/v1/object/public/"
        f"{settings.supabase_bucket}/{path}"
    )


def attach_audio(
    db,
    settings,
    word_id: str,
    data: bytes,
    content_type: str,
    admin_id: int,
) -> dict:
    if not settings.supabase_url or not settings.supabase_service_key:
        raise ApiError(
            503,
            "storage_off",
            "Audio storage is not set up yet.",
        )

    content_type = content_type.split(";")[0].strip().lower()
    extension = AUDIO_TYPES.get(content_type)

    if not extension:
        raise ApiError(
            415,
            "bad_type",
            "Send an mp3, m4a, wav, ogg or webm audio file.",
        )

    if not data or len(data) > settings.max_upload:
        raise ApiError(
            413,
            "too_large",
            "The audio file is empty or too large.",
        )

    word_exists = db.execute(
        "SELECT 1 FROM words WHERE id = ?",
        (word_id,),
    ).fetchone()

    if not word_exists:
        raise ApiError(404, "not_found", "That word was not found.")

    path = f"words/{word_id}-{secrets.token_hex(4)}.{extension}"
    url = upload_to_supabase(settings, path, data, content_type)

    with db.tx():
        db.execute(
            """
            INSERT INTO audio_files (
                id, word_id, storage_path, url, content_type,
                size, uploaded_by, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                new_id("au_"),
                word_id,
                path,
                url,
                content_type,
                len(data),
                admin_id,
                int(time.time()),
            ),
        )

        db.execute(
            "UPDATE words SET audio = ? WHERE id = ?",
            (url, word_id),
        )

    bump_content()

    return {
        "wordId": word_id,
        "audio": url,
    }
