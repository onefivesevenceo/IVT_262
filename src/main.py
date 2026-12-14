"""Сборка приложения с SQLAlchemy и одной транзакцией на команду CLI."""

import sys
from decimal import InvalidOperation

import uvicorn
from sqlalchemy.exc import DataError, IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from src.assembly import build_finance
from src.cli.terminal_interface import TerminalInterface
from src.database.session import SessionFactory
from src.repositories.category import SQLAlchemyCategoryRepository
from src.repositories.user import SQLAlchemyUserRepository
from src.services.category import CategoryService


def build_interface(session: Session, user_id: int) -> TerminalInterface:
    """Собирает сервисы поверх одной сессии текущей команды."""
    finance = build_finance(session)
    return TerminalInterface(
        user_id=user_id,
        account_service=finance.accounts,
        tx_service=finance.transactions,
        budget_service=finance.budgets,
        category_service=finance.categories,
        export_service=finance.export,
    )


def initialize_profile() -> int:
    """Повторяемо создает учебный профиль CLI и начальные категории.

    Авторизация остается за рамками консольного прототипа. Маркер !disabled
    не является хэшем реального пароля и не допускает входа в учетную запись.
    """
    with SessionFactory.begin() as session:
        users = SQLAlchemyUserRepository(session)
        email = "cli@capitaltracker.local"
        user = users.by_email(email)
        if user is None:
            user = users.add("CLI", email, "!disabled")
        CategoryService(SQLAlchemyCategoryRepository(session)).seed_defaults(user.id)
        return user.id


def run_application() -> None:
    """Обрабатывает команды, фиксируя успех и откатывая ошибочные изменения."""
    user_id = initialize_profile()
    while True:
        try:
            with SessionFactory.begin() as session:
                keep_running = build_interface(session, user_id).run_once()
            if not keep_running:
                break
        except (InvalidOperation, ValueError, PermissionError) as err:
            print(f"[!] Ошибка: {err}. Изменения команды отменены.")
        except (IntegrityError, DataError):
            print("[!] Нарушено ограничение базы данных. Изменения команды отменены.")


def main() -> None:
    """Запускает веб-сервер или консольный интерфейс."""
    if sys.argv[1:] == ["--web"]:
        uvicorn.run("src.web.app:app", host="0.0.0.0", port=8000)
        return
    try:
        run_application()
    except (KeyboardInterrupt, EOFError):
        print("\n[!] Ввод завершен. Незавершенная команда отменена.")
    except SQLAlchemyError:
        print(
            "[!] База данных недоступна или схема не подготовлена. "
            "Проверьте DATABASE_URL, запустите docker compose up -d "
            "и uv run alembic upgrade head."
        )
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
