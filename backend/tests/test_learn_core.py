"""Checks for the lesson logic that need no web framework (run with: python tests/test_learn_core.py)."""
import json
import threading
from pathlib import Path

from app import learn
from app.db import Database

ROOT = Path(__file__).resolve().parents[1]


def fresh():
    db = Database(":memory:")
    learn.create_tables(db)
    return db


def test_seed_fills_empty_database_once():
    db = fresh()
    assert learn.ensure_seeded(db) is True
    assert learn.ensure_seeded(db) is False  # never overwrites
    content = learn.build_content(db, full=True)
    words = [w for lv in content["levels"] for u in lv["units"] for l in u["lessons"] for w in l["words"]]
    assert len(words) >= 30
    assert not any("Ibani word" in w["ibani"] for w in words)  # no placeholders


def test_seed_replaces_legacy_placeholder_words():
    db = fresh()
    learn.seed_content(db, {
        "levels": [{
            "id": "legacy", "title": "Old", "units": [{
                "id": "old-unit", "title": "Old", "lessons": [{
                    "id": "old-lesson", "title": "Old", "words": [{
                        "id": "old-word", "ibani": "Ibani word 27",
                        "english": "Meaning 27", "sample": False,
                    }],
                }],
            }],
        }],
    })

    assert learn.ensure_seeded(db) is True
    content = learn.build_content(db, full=True)
    words = [w for lv in content["levels"] for u in lv["units"] for l in u["lessons"] for w in l["words"]]
    assert words and not any("Ibani word" in w["ibani"] for w in words)
    assert learn.ensure_seeded(db) is False


def test_guest_content_is_trimmed():
    db = fresh()
    learn.ensure_seeded(db)
    full = learn.build_content(db, full=True)
    guest = learn.build_content(db, full=False)
    count = lambda c: sum(len(l["words"]) for lv in c["levels"] for u in lv["units"] for l in u["lessons"])
    assert 0 < count(guest) < count(full)


def test_content_json_is_cached_and_cleared_by_edits():
    db = fresh()
    learn.ensure_seeded(db)
    learn.bump_content()
    body1, etag1 = learn.get_content_json(db, True)
    body2, etag2 = learn.get_content_json(db, True)
    assert body1 is body2 and etag1 == etag2  # second call reused the first
    assert etag1 != learn.get_content_json(db, False)[1]  # guest and member copies differ
    json.loads(body1)
    learn.bump_content()
    assert learn.get_content_json(db, True)[0] is not body1


def test_search_treats_percent_and_underscore_as_plain_text():
    db = fresh()
    learn.ensure_seeded(db)
    assert learn.search_words(db, "%") == []
    assert learn.search_words(db, "_") == []
    assert learn.search_words(db, "good")  # normal search still works


def test_every_game_the_app_has_is_accepted():
    db = fresh()
    for game in ("fishing", "match", "listen", "spell", "history"):
        assert learn.finish_game(db, 5, game, 50)["coins"] == 2


def test_reset_progress_clears_everything():
    db = fresh()
    learn.ensure_seeded(db)
    learn.finish_game(db, 1, "match", 100)
    assert learn.get_progress(db, 1)["coins"] > 0
    p = learn.reset_progress(db, 1)
    assert p["coins"] == 0 and p["bait"] == 3 and p["gameBest"] == {} and p["needsImport"] is False


def test_streak_day_uses_configured_timezone():
    learn.set_timezone("Africa/Lagos")
    lagos = learn.today()
    learn.set_timezone("Pacific/Kiritimati")  # UTC+14, a different calendar day for hours each day
    assert len(learn.today()) == 10
    learn.set_timezone("Not/AZone")  # bad name must not crash
    assert len(learn.today()) == 10
    learn.set_timezone("Africa/Lagos")
    assert learn.today() == lagos


def test_many_threads_share_one_connection_safely():
    db = fresh()
    learn.ensure_seeded(db)
    errors = []

    def work(uid):
        try:
            for _ in range(15):
                learn.finish_game(db, uid, "match", 50)
                learn.get_progress(db, uid)
                learn.spend_bait(db, uid, 1) if uid % 2 else None
        except Exception as e:  # noqa: BLE001
            if getattr(e, "status", None) != 409:  # "no bait left" is a normal answer
                errors.append(repr(e))

    threads = [threading.Thread(target=work, args=(i,)) for i in range(1, 17)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert not errors, errors[:3]


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok  ", t.__name__)
    print(f"{len(tests)} passed")
