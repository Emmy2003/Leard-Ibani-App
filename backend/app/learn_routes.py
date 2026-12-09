from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from . import learn
from .service import ApiError


router = APIRouter(prefix="/api")

service = None
settings = None
db = None


def setup(the_service, the_settings):
    global service, settings, db
    service = the_service
    settings = the_settings
    # One shared connection (and one lock) for accounts and lessons alike.
    db = service.db
    learn.set_timezone(settings.timezone)
    learn.create_tables(db)
    learn.ensure_seeded(db)


def read_token(authorization: str | None) -> str:
    return (authorization or "").removeprefix("Bearer ").strip()


def get_user(authorization: str | None = Header(default=None)):
    token = read_token(authorization)
    row = service.user_from_token(token, verified_only=True) if token else None

    if not row:
        raise ApiError(401, "unauthorized", "Please log in again.")

    return row


def maybe_user(authorization: str | None = Header(default=None)):
    token = read_token(authorization)
    return service.user_from_token(token, verified_only=True) if token else None


def get_admin(user=Depends(get_user)):
    if str(user["email"]).lower() not in settings.admin_emails:
        raise ApiError(403, "forbidden",
                       "You do not have permission to do that.")

    return user


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LessonDone(Strict):
    lessonId: str = Field(max_length=80)
    correct: int = Field(ge=0, le=500)
    total: int = Field(ge=1, le=500)


class StoryDone(Strict):
    storyId: str = Field(max_length=80)
    correct: int | None = Field(default=None, ge=0, le=500)
    total: int | None = Field(default=None, ge=0, le=500)
    answers: list[int] | None = Field(default=None, max_length=100)


class GameDone(Strict):
    game: str = Field(max_length=20)
    score: int = Field(ge=0, le=5000)


class BaitSpend(Strict):
    amount: int = Field(default=1, ge=1, le=5)


class ProgressImport(Strict):
    completedLessons: list[str] = Field(default=[], max_length=500)
    storiesDone: list[str] = Field(default=[], max_length=100)
    gameBest: dict[str, int] = Field(default={}, max_length=10)
    coins: int = 0
    bait: int = 3
    streak: int = 0
    longestStreak: int = 0
    lastActiveDate: str | None = Field(default=None, max_length=10)


class Favourite(Strict):
    type: str = Field(max_length=20)
    id: str = Field(max_length=80)


class LevelIn(Strict):
    order: int | None = Field(default=None, ge=0, le=1000)
    title: str | None = Field(default=None, min_length=1, max_length=120)
    comingSoon: bool | None = None
    live: bool | None = None


class UnitIn(Strict):
    order: int | None = Field(default=None, ge=0, le=1000)
    title: str | None = Field(default=None, min_length=1, max_length=120)
    levelId: str | None = Field(default=None, max_length=80)


class LessonIn(Strict):
    order: int | None = Field(default=None, ge=0, le=1000)
    title: str | None = Field(default=None, min_length=1, max_length=120)
    unitId: str | None = Field(default=None, max_length=80)
    live: bool | None = None


class WordIn(Strict):
    order: int | None = Field(default=None, ge=0, le=10000)
    ibani: str | None = Field(default=None, min_length=1, max_length=120)
    english: str | None = Field(default=None, min_length=1, max_length=200)
    lessonId: str | None = Field(default=None, max_length=80)
    sample: bool | None = None


class Page(Strict):
    text: str = Field(max_length=3000)


class Question(Strict):
    q: str = Field(max_length=300)
    options: list[str] = Field(min_length=2, max_length=6)
    answer: int = Field(ge=0)

    @model_validator(mode="after")
    def answer_is_an_option(self):
        if self.answer >= len(self.options):
            raise ValueError("answer must point at one of the options")
        return self


class Source(Strict):
    title: str = Field(max_length=200)
    url: str = Field(max_length=500, pattern=r"^https?://")


class StoryIn(Strict):
    order: int | None = Field(default=None, ge=0, le=1000)
    title: str | None = Field(default=None, min_length=1, max_length=150)
    scene: str | None = Field(default=None, max_length=80)
    summary: str | None = Field(default=None, max_length=600)
    minutes: int | None = Field(default=None, ge=1, le=120)
    sample: bool | None = None
    pages: list[Page] | None = Field(default=None, max_length=60)
    quiz: list[Question] | None = Field(default=None, max_length=30)
    sources: list[Source] | None = Field(default=None, max_length=20)
    live: bool | None = None


class VideoIn(Strict):
    order: int | None = Field(default=None, ge=0, le=1000)
    title: str | None = Field(default=None, min_length=1, max_length=150)
    category: str | None = Field(default=None, max_length=60)
    channel: str | None = Field(default=None, max_length=80)
    youtubeId: str | None = Field(default=None, pattern=r"^[A-Za-z0-9_-]{11}$")
    duration: str | None = Field(default=None, max_length=12)
    views: str | None = Field(default=None, max_length=20)
    published: str | None = Field(default=None, max_length=40)
    description: str | None = Field(default=None, max_length=600)
    live: bool | None = None


BODIES = {
    "levels": LevelIn,
    "units": UnitIn,
    "lessons": LessonIn,
    "words": WordIn,
    "stories": StoryIn,
    "videos": VideoIn,
}


def check_body(resource: str, body: dict) -> dict:
    if resource not in BODIES:
        raise ApiError(404, "not_found", "Unknown content type.")

    try:
        item = BODIES[resource].model_validate(body)
    except ValidationError as error:
        fields = sorted({
            str(item["loc"][0])
            for item in error.errors()
            if item.get("loc")
        })
        raise ApiError(
            422,
            "invalid_request",
            "These fields are not valid: " + ", ".join(fields),
        )

    return item.model_dump(exclude_unset=True, exclude_none=True)


@router.get("/content")
def content(request: Request, user=Depends(maybe_user)):
    body, etag = learn.get_content_json(db, full=user is not None)
    headers = {
        "ETag": etag,
        # Safe to keep, but ask the server each time; a match costs a 304 with no body.
        "Cache-Control": "private, no-cache",
        "Vary": "Authorization",
    }

    if request.headers.get("if-none-match") == etag:
        return Response(status_code=304, headers=headers)

    return Response(body, media_type="application/json", headers=headers)


@router.get("/words")
def words(search: str = "", user=Depends(get_user)):
    if not search.strip():
        raise ApiError(422, "invalid_request", "Type something to search for.")

    return learn.search_words(db, search)


@router.get("/words/{word_id}")
def one_word(word_id: str, user=Depends(get_user)):
    return learn.get_word(db, word_id)


@router.get("/progress")
def progress(user=Depends(get_user)):
    return learn.get_progress(db, int(user["id"]))


@router.post("/progress/import")
def progress_import(b: ProgressImport, user=Depends(get_user)):
    return learn.import_local_progress(db, int(user["id"]), b.model_dump())


@router.post("/progress/lesson")
def progress_lesson(b: LessonDone, user=Depends(get_user)):
    return learn.complete_lesson(
        db, int(user["id"]), b.lessonId, b.correct, b.total
    )


@router.post("/progress/story")
def progress_story(b: StoryDone, user=Depends(get_user)):
    return learn.complete_story(
        db, int(user["id"]), b.storyId, b.correct, b.total, b.answers
    )


@router.post("/progress/game")
def progress_game(b: GameDone, user=Depends(get_user)):
    return learn.finish_game(db, int(user["id"]), b.game, b.score)


@router.post("/progress/bait")
def progress_bait(b: BaitSpend, user=Depends(get_user)):
    return learn.spend_bait(db, int(user["id"]), b.amount)


@router.post("/progress/reset")
def progress_reset(user=Depends(get_user)):
    return learn.reset_progress(db, int(user["id"]))


@router.get("/favourites")
def favourites(user=Depends(get_user)):
    return learn.list_favourites(db, int(user["id"]))


@router.post("/favourites", status_code=201)
def add_favourite(b: Favourite, user=Depends(get_user)):
    learn.add_favourite(db, int(user["id"]), b.type, b.id)
    return {"ok": True}


@router.delete("/favourites/{item_type}/{item_id}")
def remove_favourite(item_type: str, item_id: str, user=Depends(get_user)):
    learn.remove_favourite(db, int(user["id"]), item_type, item_id)
    return {"ok": True}


@router.get("/admin/users")
def admin_users(admin=Depends(get_admin)):
    return learn.list_users(db)


@router.get("/admin/reports")
def admin_reports(admin=Depends(get_admin)):
    return learn.list_reports(db)


@router.post("/admin/{resource}", status_code=201)
def admin_create(resource: str, body: dict, admin=Depends(get_admin)):
    return learn.create_item(db, resource, check_body(resource, body))


@router.patch("/admin/{resource}/{item_id}")
def admin_update(resource: str, item_id: str, body: dict, admin=Depends(get_admin)):
    return learn.update_item(db, resource, item_id, check_body(resource, body))


@router.delete("/admin/{resource}/{item_id}")
def admin_delete(resource: str, item_id: str, admin=Depends(get_admin)):
    if resource not in BODIES:
        raise ApiError(404, "not_found", "Unknown content type.")

    learn.delete_item(db, resource, item_id)
    return {"ok": True}


@router.put("/admin/words/{word_id}/audio")
async def admin_word_audio(
    word_id: str,
    request: Request,
    admin=Depends(get_admin),
):
    data = await request.body()
    content_type = request.headers.get("content-type", "")

    return await run_in_threadpool(
        learn.attach_audio,
        db,
        settings,
        word_id,
        data,
        content_type,
        int(admin["id"]),
    )
