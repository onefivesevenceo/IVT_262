import os
import secrets
from collections.abc import Iterator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from src.assembly import build_finance
from src.database.session import SessionFactory
from src.repositories.category import SQLAlchemyCategoryRepository
from src.repositories.user import SQLAlchemyUserRepository
from src.services.auth import AuthService
from src.services.category import CategoryService
from src.services.dashboard import DashboardFacade

secret = os.environ.get("JWT_SECRET") or secrets.token_urlsafe(48)


def get_session() -> Iterator[Session]:
    """Фиксирует изменения запроса до отправки ответа."""
    with SessionFactory.begin() as session:
        yield session


Db = Annotated[Session, Depends(get_session, scope="function")]


def get_facade(db: Db) -> DashboardFacade:
    """Передаёт сессию запроса общей сборке финансовых сервисов."""
    return build_finance(db)


def auth_service(db: Db) -> AuthService:
    """Собирает сервис учетных записей."""
    return AuthService(
        SQLAlchemyUserRepository(db), CategoryService(SQLAlchemyCategoryRepository(db))
    )


session_cookie = APIKeyCookie(
    name="access_token",
    auto_error=False,
    description="Cookie устанавливается при входе или запуске демоверсии.",
)


def current_user(token: Annotated[str | None, Depends(session_cookie)]) -> int:
    """Получает владельца из подписанного токена с проверкой срока."""
    try:
        claims = jwt.decode(
            token or "",
            secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as err:
        raise HTTPException(401, "Войдите в личный кабинет.") from err


Owner = Annotated[int, Depends(current_user)]
Auth = Annotated[AuthService, Depends(auth_service)]


def writing_owner(owner: Owner, auth: Auth) -> int:
    """Сериализует веб-записи владельца до чтения остатков сервисом."""
    auth.lock_profile(owner)
    return owner


WritingOwner = Annotated[int, Depends(writing_owner)]
Finance = Annotated[DashboardFacade, Depends(get_facade)]
