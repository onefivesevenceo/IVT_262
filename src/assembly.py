"""Единая сборка сервисов для команды CLI и запроса FastAPI."""

from sqlalchemy.orm import Session

from src.repositories.account import SQLAlchemyAccountRepository
from src.repositories.budget import SQLAlchemyBudgetRepository
from src.repositories.category import SQLAlchemyCategoryRepository
from src.repositories.transaction import SQLAlchemyTransactionRepository
from src.services.account import AccountService
from src.services.budget import BudgetService
from src.services.category import CategoryService
from src.services.dashboard import DashboardFacade
from src.services.export import ExportService
from src.services.transaction import TransactionService


def build_finance(db: Session) -> DashboardFacade:
    """Собирает финансовые сервисы на одной сессии."""
    accounts = SQLAlchemyAccountRepository(db)
    categories = SQLAlchemyCategoryRepository(db)
    transactions = SQLAlchemyTransactionRepository(db)
    return DashboardFacade(
        AccountService(accounts),
        CategoryService(categories),
        TransactionService(transactions, accounts, categories),
        BudgetService(SQLAlchemyBudgetRepository(db), transactions, categories),
        ExportService(accounts, categories),
    )
