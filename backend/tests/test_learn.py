import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from app import config, db as dbmod, learn, learn_routes
from app.service import ApiError


def word(id, ibani, english):
    return {"id": id, "ibani": ibani, "english": english, "audio": "", "sample": False}


CONTENT = {
    "meta": {"sample": True},
    "goals": [{"id": "g1", "label": "Talk to family"}],
    "levels": [
        {
            "id": "l1",
            "order": 1,
            "title": "Level 1",
            "units": [
                {
                    "id": "u1",
                    "title": "Unit 1",
                    "lessons": [
                        {"id": "a", "title": "Greetings", "words": [
                            word("w1", "Ndi", "Hello"), word("w2", "Kala", "Thanks")]},
                    ],
                },
                {
                    "id": "u2",
                    "title": "Unit 2",
                    "lessons": [
                        {"id": "b", "title": "Family", "words": [
                            word("w3", "Mama", "Mother")]},
                        {"id": "c", "title": "Food", "words": [
                            word("w4", "Fie", "Fish")]},
                    ],
                },
            ],
        },
        {"id": "l2", "order": 2, "title": "Level 2",
            "units": [], "comingSoon": True},
    ],
    "stories": [
        {
            "id": "s1",
            "title": "First story",
            "pages": [{"text": "Once"}],
            "quiz": [
                {"q": "Q1", "options": ["x", "y"], "answer": 1},
                {"q": "Q2", "options": ["x", "y"], "answer": 0},
            ],
        },
        {
            "id": "s2",
            "title": "Second story",
            "pages": [{"text": "Later"}],
            "quiz": [{"q": "Q", "options": ["x", "y"], "answer": 0}],
        },
    ],
    "videos": [{"id": "v1", "title": "Intro", "category": "Basics", "youtubeId": "abcdefghijk"}],
}

USERS = {"user": (1, "user@x.com"), "other": (2, "other@x.com"),
         "admin": (3, "admin@x.com")}


class FakeService:
    def user_from_token(self, token, verified_only=False):
        if token in USERS:
            user_id, email = USERS[token]
            return {"id": user_id, "email": email}
        return None


@pytest.fixture()
def client(tmp_path, monkeypatch):
    settings = config.Settings(
        database_url=f"sqlite:///{tmp_path}/t.db",
        admin_emails=("admin@x.com",),
        supabase_url="https://demo.supabase.co",
        supabase_service_key="secret",
        max_upload=1000,
    )
    service = FakeService()
    service.db = dbmod.connect(settings.database_url)
    learn_routes.setup(service, settings)
    learn.seed_content(learn_routes.db, CONTENT, replace=True)

    uploads = []

    def fake_upload(settings, path, data, content_type):
        uploads.append(path)
        return "https://demo.supabase.co/storage/v1/object/public/audio/" + path

    monkeypatch.setattr(learn, "upload_to_supabase", fake_upload)

    app = FastAPI()

    @app.exception_handler(ApiError)
    async def handle_api_error(_: Request, e: ApiError):
        return JSONResponse({"error": {"code": e.code, "message": e.message}}, status_code=e.status)

    app.include_router(learn_routes.router)
    test_client = TestClient(app)
    test_client.uploads = uploads
    return test_client


def as_(token):
    return {"Authorization": f"Bearer {token}"}


def finish_lesson(client, lesson_id, correct, total, token="user"):
    body = {"lessonId": lesson_id, "correct": correct, "total": total}
    return client.post("/api/progress/lesson", json=body, headers=as_(token))


def answer_story(client, story_id, token="user", **body):
    return client.post("/api/progress/story", json={"storyId": story_id, **body}, headers=as_(token))


def upload_audio(client, word_id, data=b"x" * 100, content_type="audio/mpeg", token="admin"):
    headers = {**as_(token), "Content-Type": content_type}
    return client.put(f"/api/admin/words/{word_id}/audio", content=data, headers=headers)


def test_logged_in_user_gets_full_course(client):
    data = client.get("/api/content", headers=as_("user")).json()
    assert data["goals"][0]["id"] == "g1"
    assert [level["id"] for level in data["levels"]] == ["l1", "l2"]
    assert data["levels"][0]["units"][1]["lessons"][0]["words"][0]["ibani"] == "Mama"
    assert len(data["stories"][1]["quiz"]) == 1


def test_guest_gets_only_first_unit_and_first_story(client):
    data = client.get("/api/content").json()
    units = data["levels"][0]["units"]
    assert len(units[0]["lessons"][0]["words"]) == 2
    assert units[1]["lessons"][0]["words"] == []
    assert data["stories"][0]["pages"]
    assert data["stories"][1]["pages"] == []

    bad_token = client.get("/api/content", headers=as_("bad-token")).json()
    assert bad_token["stories"][1]["pages"] == []


def test_word_search_needs_login(client):
    h = as_("user")
    assert client.get("/api/words?search=hello").status_code == 401
    assert [w["id"] for w in client.get(
        "/api/words?search=HELLO", headers=h).json()] == ["w1"]
    assert client.get("/api/words/w2", headers=h).json()["ibani"] == "Kala"
    assert client.get("/api/words/nope", headers=h).status_code == 404
    assert client.get("/api/words?search=%20", headers=h).status_code == 422


def test_progress_requires_login(client):
    assert client.get("/api/progress").status_code == 401


def test_lesson_is_locked_until_earlier_one_is_done(client):
    assert finish_lesson(client, "b", 5, 5).status_code == 403


def test_lesson_scoring_and_rewards(client):
    low = finish_lesson(client, "a", 1, 5).json()
    assert low["passed"] is False
    assert low["coins"] == 0

    first = finish_lesson(client, "a", 5, 5).json()
    assert first["passed"]
    assert (first["coins"], first["bait"], first["streak"],
            first["newWords"]) == (20, 1, 1, 2)

    repeat = finish_lesson(client, "a", 5, 5).json()
    assert (repeat["coins"], repeat["bait"], repeat["newWords"]) == (3, 0, 0)

    progress = client.get("/api/progress", headers=as_("user")).json()
    assert progress["completedLessons"] == ["a"]
    assert sorted(progress["wordsLearned"]) == ["w1", "w2"]
    assert (progress["coins"], progress["bait"],
            progress["streak"]) == (23, 4, 1)


def test_lesson_bad_input(client):
    finish_lesson(client, "a", 5, 5)
    assert finish_lesson(client, "b", 3, 5).status_code == 200
    assert finish_lesson(client, "c", 9, 5).status_code == 422
    assert finish_lesson(client, "zzz", 1, 1).status_code == 404


def test_progress_is_separate_per_user(client):
    finish_lesson(client, "a", 5, 5, token="user")
    other = client.get("/api/progress", headers=as_("other")).json()
    assert other["coins"] == 0
    assert other["completedLessons"] == []


def test_story_is_graded_by_the_server(client):
    both = answer_story(client, "s1", answers=[1, 0]).json()
    assert both["passed"] and both["first"]
    assert both["coins"] == 15

    wrong = answer_story(client, "s2", answers=[1]).json()
    assert wrong["passed"] is False
    assert wrong["coins"] == 0

    progress = client.get("/api/progress", headers=as_("user")).json()
    assert progress["storiesDone"] == ["s1"]
    assert progress["storyBest"] == {"s1": 100, "s2": 0}


def test_story_repeat_and_bad_input(client):
    answer_story(client, "s1", answers=[1, 0])
    repeat = answer_story(client, "s1", correct=2, total=2).json()
    assert repeat["coins"] == 3
    assert repeat["first"] is False

    assert answer_story(client, "s1", answers=[1]).status_code == 422
    assert answer_story(client, "s1", correct=5, total=2).status_code == 422
    assert answer_story(client, "nope", answers=[]).status_code == 404


def test_games(client):
    h = as_("user")
    first = client.post(
        "/api/progress/game", json={"game": "fishing", "score": 120}, headers=h).json()
    assert first == {"coins": 4, "newBest": True}

    lower = client.post("/api/progress/game",
                        json={"game": "fishing", "score": 50}, headers=h).json()
    assert lower["newBest"] is False
    assert client.get(
        "/api/progress", headers=h).json()["gameBest"] == {"fishing": 120}

    assert client.post("/api/progress/game",
                       json={"game": "chess", "score": 5}, headers=h).status_code == 422
    assert client.post("/api/progress/game",
                       json={"game": "match", "score": 999999}, headers=h).status_code == 422


def test_bait_runs_out(client):
    h = as_("user")
    assert client.post("/api/progress/bait", json={},
                       headers=h).json() == {"bait": 2}
    client.post("/api/progress/bait", json={"amount": 2}, headers=h)
    assert client.post("/api/progress/bait", json={},
                       headers=h).status_code == 409


def test_guest_progress_can_be_imported_only_once(client):
    h = as_("user")
    assert client.get("/api/progress", headers=h).json()["needsImport"] is True

    body = {
        "completedLessons": ["a", "not-a-lesson"],
        "coins": 99999,
        "bait": 50,
        "gameBest": {"match": 70, "bogus": 5},
    }
    imported = client.post("/api/progress/import", json=body, headers=h).json()
    assert imported["completedLessons"] == ["a"]
    assert (imported["coins"], imported["bait"]) == (500, 10)
    assert imported["gameBest"] == {"match": 70}
    assert imported["needsImport"] is False

    again = client.post("/api/progress/import",
                        json={"coins": 400}, headers=h).json()
    assert again["coins"] == 500


def test_favourites(client):
    h = as_("user")
    assert client.post(
        "/api/favourites", json={"type": "word", "id": "w1"}, headers=h).status_code == 201
    client.post("/api/favourites",
                json={"type": "word", "id": "w1"}, headers=h)
    client.post("/api/favourites",
                json={"type": "story", "id": "s1"}, headers=h)

    assert client.post(
        "/api/favourites", json={"type": "word", "id": "nope"}, headers=h).status_code == 404
    assert client.post(
        "/api/favourites", json={"type": "pizza", "id": "w1"}, headers=h).status_code == 404
    assert len(client.get("/api/favourites", headers=h).json()) == 2
    assert client.get("/api/favourites", headers=as_("other")).json() == []

    client.delete("/api/favourites/word/w1", headers=h)
    assert client.get("/api/favourites",
                      headers=h).json() == [{"type": "story", "id": "s1"}]


def test_delete_user_data(client):
    h = as_("user")
    finish_lesson(client, "a", 5, 5)
    client.post("/api/favourites",
                json={"type": "word", "id": "w1"}, headers=h)

    learn.delete_user_data(learn_routes.db, 1)

    assert client.get(
        "/api/progress", headers=h).json()["completedLessons"] == []
    assert client.get("/api/favourites", headers=h).json() == []


def test_admin_routes_are_closed_to_others(client):
    assert client.get("/api/admin/users").status_code == 401
    assert client.post(
        "/api/admin/levels", json={"title": "X"}, headers=as_("user")).status_code == 403
    assert client.delete("/api/admin/words/w1",
                         headers=as_("user")).status_code == 403
    assert upload_audio(client, "w1", token="user").status_code == 403


def test_admin_can_add_edit_and_hide_content(client):
    h = as_("admin")
    user = as_("user")

    unit = client.post(
        "/api/admin/units", json={"title": "Unit 3", "levelId": "l1"}, headers=h).json()["id"]
    lesson = client.post(
        "/api/admin/lessons", json={"title": "Colours", "unitId": unit}, headers=h).json()["id"]
    word_id = client.post(
        "/api/admin/words", json={"ibani": "Pele", "english": "Red", "lessonId": lesson}, headers=h
    ).json()["id"]

    levels = client.get("/api/content", headers=user).json()["levels"]
    assert levels[0]["units"][2]["lessons"][0]["words"][0]["english"] == "Red"

    client.patch(f"/api/admin/words/{word_id}",
                 json={"english": "Crimson"}, headers=h)
    assert client.get(f"/api/words/{word_id}",
                      headers=user).json()["english"] == "Crimson"

    client.patch(f"/api/admin/lessons/{lesson}",
                 json={"live": False}, headers=h)
    levels = client.get("/api/content", headers=user).json()["levels"]
    assert levels[0]["units"][2]["lessons"] == []


def test_admin_bad_input(client):
    h = as_("admin")
    def post(path, body): return client.post(
        path, json=body, headers=h).status_code

    assert post("/api/admin/words",
                {"ibani": "x", "english": "y", "lessonId": "missing"}) == 404
    assert post("/api/admin/words", {"ibani": "x"}) == 422
    assert post("/api/admin/words",
                {"ibani": "x", "english": "y", "lessonId": "a", "evil": 1}) == 422
    assert post("/api/admin/robots", {}) == 404
    assert client.patch("/api/admin/units/gone",
                        json={"title": "x"}, headers=h).status_code == 404


def test_deleting_a_unit_removes_its_lessons_and_words(client):
    h = as_("admin")
    unit = client.post(
        "/api/admin/units", json={"title": "Unit 3", "levelId": "l1"}, headers=h).json()["id"]
    lesson = client.post(
        "/api/admin/lessons", json={"title": "Colours", "unitId": unit}, headers=h).json()["id"]
    word_id = client.post(
        "/api/admin/words", json={"ibani": "Pele", "english": "Red", "lessonId": lesson}, headers=h
    ).json()["id"]

    client.delete(f"/api/admin/units/{unit}", headers=h)

    assert client.get(f"/api/words/{word_id}",
                      headers=as_("user")).status_code == 404


def test_admin_stories_and_videos(client):
    h = as_("admin")
    story = {
        "title": "New",
        "pages": [{"text": "Hi"}],
        "quiz": [{"q": "?", "options": ["a", "b"], "answer": 1}],
        "sources": [{"title": "Book", "url": "https://x.org"}],
    }
    story_id = client.post("/api/admin/stories",
                           json=story, headers=h).json()["id"]
    stories = client.get("/api/content", headers=as_("user")).json()["stories"]
    assert stories[-1]["id"] == story_id
    assert stories[-1]["quiz"][0]["answer"] == 1

    bad_story = {
        **story, "quiz": [{"q": "?", "options": ["a", "b"], "answer": 5}]}
    assert client.post("/api/admin/stories", json=bad_story,
                       headers=h).status_code == 422

    assert client.post(
        "/api/admin/videos", json={"title": "V", "youtubeId": "not-an-id"}, headers=h).status_code == 422
    assert client.post(
        "/api/admin/videos", json={"title": "V", "youtubeId": "ABCDEFGHIJK"}, headers=h).status_code == 201
    assert len(client.get("/api/content",
               headers=as_("user")).json()["videos"]) == 2


def test_admin_lists_hide_password_hashes(client):
    db = learn_routes.db
    db.execute(
        "INSERT INTO users (id, email, name, pw, verified, created_at) VALUES (1, 'user@x.com', 'Una', 'SECRET-HASH', 1, 5)"
    )
    db.execute(
        "INSERT INTO reports (id, user_id, page, message, created_at) VALUES (1, 1, '/home', 'typo here', 6)"
    )

    users = client.get("/api/admin/users", headers=as_("admin")).json()
    assert users[0]["email"] == "user@x.com"
    assert "pw" not in users[0]
    assert "SECRET-HASH" not in str(users)

    reports = client.get("/api/admin/reports", headers=as_("admin")).json()
    assert reports[0]["message"] == "typo here"


def test_audio_upload_is_linked_to_the_word(client):
    response = upload_audio(client, "w1")
    url = response.json()["audio"]
    assert response.status_code == 200
    assert url.startswith(
        "https://demo.supabase.co/storage/v1/object/public/audio/words/w1-")

    assert client.get("/api/words/w1", headers=as_("user")
                      ).json()["audio"] == url
    content = client.get("/api/content", headers=as_("user")).json()
    assert content["levels"][0]["units"][0]["lessons"][0]["words"][0]["audio"] == url
    assert len(client.uploads) == 1


def test_audio_rejects_bad_uploads(client):
    assert upload_audio(
        client, "w1", content_type="text/html").status_code == 415
    assert upload_audio(
        client, "w1", content_type="application/x-msdownload").status_code == 415
    assert upload_audio(client, "w1", data=b"x" * 2000).status_code == 413
    assert upload_audio(client, "w1", data=b"").status_code == 413
    assert upload_audio(client, "nope").status_code == 404
    assert client.uploads == []


def test_audio_needs_storage_settings(client):
    learn_routes.settings = config.Settings(
        database_url=learn_routes.settings.database_url,
        admin_emails=("admin@x.com",),
    )
    assert upload_audio(client, "w1").status_code == 503
