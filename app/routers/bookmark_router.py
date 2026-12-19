from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories.bookmark_repository import BookmarkRepository
from app.schemas.bookmark import BookmarkCreate, BookmarkRead
from app.services.bookmark_service import BookmarkService

router = APIRouter(prefix="/bookmarks", tags=["bookmarks"])


def get_bookmark_service(db: Annotated[Session, Depends(get_db)]) -> BookmarkService:
    return BookmarkService(BookmarkRepository(db))


def get_current_user_id(x_user_id: Annotated[str | None, Header(description="Caller identity")] = None) -> str:
    if not x_user_id or not x_user_id.strip():
        raise MissingUserError
    return x_user_id.strip()


class MissingUserError(Exception):
    pass


@router.post(
    "",
    response_model=BookmarkRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a bookmark",
    responses={status.HTTP_200_OK: {"description": "Existing bookmark returned for a duplicate"}},
)
def create_bookmark(
    payload: BookmarkCreate,
    service: Annotated[BookmarkService, Depends(get_bookmark_service)],
    user_id: Annotated[str, Depends(get_current_user_id)],
) -> Response:
    bookmark, created = service.create(payload, user_id)
    body = BookmarkRead.model_validate(bookmark)
    if created:
        return JSONResponse(status_code=status.HTTP_201_CREATED, content=body.model_dump(mode="json"))
    return JSONResponse(status_code=status.HTTP_200_OK, content=body.model_dump(mode="json"))


@router.get("", response_model=list[BookmarkRead], summary="List my bookmarks")
def list_bookmarks(
    service: Annotated[BookmarkService, Depends(get_bookmark_service)],
    user_id: Annotated[str, Depends(get_current_user_id)],
) -> list[BookmarkRead]:
    return [BookmarkRead.model_validate(b) for b in service.list(user_id)]


@router.get("/{bookmark_id}", response_model=BookmarkRead, summary="Get a bookmark by id")
def get_bookmark(
    bookmark_id: int,
    service: Annotated[BookmarkService, Depends(get_bookmark_service)],
    user_id: Annotated[str, Depends(get_current_user_id)],
) -> BookmarkRead:
    bookmark = service.get(bookmark_id, user_id)
    if bookmark is None:
        raise NotFoundError(bookmark_id)
    return BookmarkRead.model_validate(bookmark)


@router.delete("/{bookmark_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a bookmark")
def delete_bookmark(
    bookmark_id: int,
    service: Annotated[BookmarkService, Depends(get_bookmark_service)],
    user_id: Annotated[str, Depends(get_current_user_id)],
) -> Response:
    if not service.delete(bookmark_id, user_id):
        raise NotFoundError(bookmark_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


class NotFoundError(Exception):
    def __init__(self, bookmark_id: int) -> None:
        self.bookmark_id = bookmark_id