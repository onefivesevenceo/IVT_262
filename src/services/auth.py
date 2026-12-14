from dataclasses import dataclass

import bcrypt

from src.models.user import User
from src.repositories.user import UserRepository
from src.services.category import CategoryService


@dataclass
class AuthService:
    """Регистрирует владельцев и проверяет учетные данные."""

    users: UserRepository
    categories: CategoryService

    def lock_profile(self, user_id: int) -> None:
        """Исключает параллельную запись и работу с удалённым профилем."""
        if not self.users.lock_for_write(user_id):
            raise PermissionError("Профиль недоступен. Войдите заново.")

    def register(self, name: str, email: str, password: str) -> User:
        """Сохраняет хеш с солью и создает категории нового владельца."""
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        user = self.users.add(name.strip(), email.lower(), hashed)
        self.categories.seed_web_defaults(user.id)
        return user

    def login(self, email: str, password: str) -> User | None:
        """Проверяет пароль веб-профиля."""
        user = self.users.by_email(email.lower())
        if (
            user
            and user.password_hash.startswith("$2")
            and bcrypt.checkpw(password.encode(), user.password_hash.encode())
        ):
            return user
        return None
