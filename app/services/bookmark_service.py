from sqlalchemy.exc import IntegrityError

from app.models.bookmark import Bookmark
from app.repositories.bookmark_repository import BookmarkRepository
from app.schemas.bookmark import BookmarkCreate


class DuplicateBookmarkError(Exception):
    def __init__(self, existing: Bookmark) -> None:
        self.existing = existing
        super().__init__("duplicate bookmark")


class BookmarkService:
    def __init__(self, repository: BookmarkRepository) -> None:
        self.repository = repository

    def create(self, payload: BookmarkCreate, user_id: str) -> tuple[Bookmark, bool]:
        existing = self.repository.find_duplicate(user_id, payload.url)
        if existing is not None:
            return existing, False
        try:
            bookmark = self.repository.create(payload, user_id)
        except IntegrityError:
            existing = self.repository.find_duplicate(user_id, payload.url)
            if existing is None:
                raise
            return existing, False
        return bookmark, True

    def get(self, bookmark_id: int, user_id: str) -> Bookmark | None:
        return self.repository.get_by_id(bookmark_id, user_id)

    def list(self, user_id: str) -> list[Bookmark]:
        return self.repository.list_by_user(user_id)

    def delete(self, bookmark_id: int, user_id: str) -> bool:
        bookmark = self.repository.get_by_id(bookmark_id, user_id)
        if bookmark is None:
            return False
        self.repository.delete(bookmark)
        return True