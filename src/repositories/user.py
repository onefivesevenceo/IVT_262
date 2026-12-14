from abc import ABC, abstractmethod
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.mappers import UserMapper
from src.database.models import UserORM
from src.models.user import User


class UserRepository(ABC):
    """Контракт хранения веб-профилей."""

    @abstractmethod
    def by_email(self, email: str) -> User | None:
        """Возвращает владельца по email."""

    @abstractmethod
    def add(self, name: str, email: str, password_hash: str) -> User:
        """Создает профиль с хешем пароля."""

    @abstractmethod
    def lock_for_write(self, user_id: int) -> bool:
        """Блокирует профиль до конца транзакции, если он существует."""


class SQLAlchemyUserRepository(UserRepository):
    """Доступ к профилям через общую сессию запроса."""

    def lock_for_write(self, user_id: int) -> bool:
        """Сериализует изменения остатков одного владельца."""
        statement = select(UserORM.id).where(UserORM.id == user_id).with_for_update()
        return self.session.scalar(statement) is not None

    def __init__(self, session: Session) -> None:
        """Принимает текущую сессию."""
        self.session = session

    def by_email(self, email: str) -> User | None:
        """Ищет профиль по нормализованному адресу."""
        row = self.session.scalar(select(UserORM).where(UserORM.email == email))
        return UserMapper.to_domain(row) if row else None

    def add(self, name: str, email: str, password_hash: str) -> User:
        """Сохраняет профиль и получает присвоенный ему ID."""
        row = UserMapper.to_orm(User(0, name, email, password_hash, datetime.now()))
        self.session.add(row)
        self.session.flush()
        return UserMapper.to_domain(row)
