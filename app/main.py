from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.database import create_tables
from app.routers import bookmark_router
from app.routers.bookmark_router import MissingUserError, NotFoundError
from app.schemas.bookmark import MAX_URL_LENGTH

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Bookmark management API with caller ownership and duplicate prevention.",
    lifespan=lifespan,
)

app.include_router(bookmark_router.router)


@app.exception_handler(NotFoundError)
async def not_found_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"error": "not_found", "message": f"Bookmark {exc.bookmark_id} not found"},
    )


@app.exception_handler(MissingUserError)
async def missing_user_handler(request: Request, exc: MissingUserError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={
            "error": "validation_failed",
            "fields": {"X-User-Id": "is required"},
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    fields: dict[str, str] = {}
    for error in exc.errors():
        key = _error_key(error)
        fields.setdefault(key, _message_for(error))
    return JSONResponse(
        status_code=400,
        content={"error": "validation_failed", "fields": fields},
    )


def _error_key(error: dict) -> str:
    location = error.get("loc", ())
    if location and location[0] in ("body", "query", "path", "header"):
        return str(location[-1]) if len(location) > 1 else str(location[0])
    return str(location[-1]) if location else "body"


def _message_for(error: dict) -> str:
    error_type = error.get("type", "")
    if error_type == "missing":
        return "is required"
    if error_type == "extra_forbidden":
        return "is not an allowed field"
    if error_type == "string_type":
        return "must be a string"
    if error_type == "string_too_long":
        return f"must be at most {MAX_URL_LENGTH} characters"
    if error_type == "int_parsing":
        return "must be an integer"
    if error_type == "value_error":
        return str(error.get("msg", "")).removeprefix("Value error, ")
    return str(error.get("msg", "invalid value"))


@app.get("/health", tags=["meta"], summary="Health check")
def health() -> dict[str, str]:
    return {"status": "ok"}