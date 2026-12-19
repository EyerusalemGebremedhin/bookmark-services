from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.bookmark import Bookmark
from app.schemas.bookmark import BookmarkCreate


class BookmarkRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, payload: BookmarkCreate, user_id: str) -> Bookmark:
        bookmark = Bookmark(user_id=user_id, url=payload.url)
        self.db.add(bookmark)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise exc
        self.db.refresh(bookmark)
        return bookmark

    def get_by_id(self, bookmark_id: int, user_id: str) -> Bookmark | None:
        statement = select(Bookmark).where(Bookmark.id == bookmark_id, Bookmark.user_id == user_id)
        return self.db.scalar(statement)

    def list_by_user(self, user_id: str) -> list[Bookmark]:
        statement = (
            select(Bookmark)
            .where(Bookmark.user_id == user_id)
            .order_by(Bookmark.created_at.desc(), Bookmark.id.desc())
        )
        return list(self.db.scalars(statement))

    def find_duplicate(self, user_id: str, url: str) -> Bookmark | None:
        statement = select(Bookmark).where(Bookmark.user_id == user_id, Bookmark.url == url)
        return self.db.scalar(statement)

    def delete(self, bookmark: Bookmark) -> None:
        self.db.delete(bookmark)
        self.db.commit()