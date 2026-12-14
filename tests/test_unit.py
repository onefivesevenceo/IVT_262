"""Модульные проверки финансовых сценариев без сети и PostgreSQL."""

from datetime import datetime
from decimal import Decimal
from unittest.mock import patch

import pytest

from src.models.account import AccountType
from src.models.transaction import TransactionType
from src.repositories.account import InMemoryAccountRepository
from src.repositories.budget import InMemoryBudgetRepository
from src.repositories.category import InMemoryCategoryRepository
from src.repositories.transaction import InMemoryTransactionRepository
from src.services.account import AccountService
from src.services.budget import BudgetService
from src.services.category import CategoryService
from src.services.dashboard import DashboardFacade
from src.services.export import ExportService
from src.services.transaction import TransactionService


@pytest.fixture
def finance() -> DashboardFacade:
    """Собирает независимый набор сервисов на каждую проверку."""
    accounts = InMemoryAccountRepository()
    categories = InMemoryCategoryRepository()
    journal = InMemoryTransactionRepository()
    return DashboardFacade(
        AccountService(accounts),
        CategoryService(categories),
        TransactionService(journal, accounts, categories),
        BudgetService(InMemoryBudgetRepository(), journal, categories),
        ExportService(accounts, categories),
    )


def test_empty_dashboard(finance: DashboardFacade) -> None:
    """Проверяет пустые коллекции и нулевой капитал нового кабинета."""
    summary = finance.summary(1)
    assert not summary.accounts and not summary.history and not summary.categories
    assert summary.total == Decimal("0")


@pytest.mark.parametrize(
    "balance", ["-9999999999999999.99", "0", "9999999999999999.99"]
)
def test_balance_bounds(finance: DashboardFacade, balance: str) -> None:
    """Сохраняет оба предела денежного диапазона без округления."""
    finance.accounts.create_account(1, "Счёт", AccountType.CASH, Decimal(balance))
    assert finance.summary(1).total == Decimal(balance)


@pytest.mark.parametrize(
    "amount", ["-10000000000000000", "10000000000000000", "0.005", "NaN", "Infinity"]
)
def test_invalid_balance(finance: DashboardFacade, amount: str) -> None:
    """Отклоняет выход за границы до записи счёта."""
    with pytest.raises(ValueError):
        finance.accounts.create_account(1, "Счёт", AccountType.DEBIT, Decimal(amount))
    assert not finance.summary(1).accounts


@pytest.mark.parametrize(("month", "year"), [(1, 1970), (12, 2100)])
@pytest.mark.parametrize(
    ("amount", "level"),
    [("79.99", "GREEN"), ("80", "YELLOW"), ("100", "YELLOW"), ("100.01", "RED")],
)
def test_budget_period(
    finance: DashboardFacade, month: int, year: int, amount: str, level: str
) -> None:
    """Подменяет только часы для граничных периодов и порогов лимита."""
    finance.categories.seed_defaults(1)
    category = finance.categories.get_user_categories(1)[0]
    account = finance.accounts.create_account(
        1, "Карта", AccountType.DEBIT, Decimal("100")
    )
    finance.budgets.set_budget(1, category.id, month, year, Decimal("100"))
    with patch("src.services.transaction.datetime") as clock:
        clock.now.return_value = datetime(year, month, 1)
        finance.transactions.register_transaction(
            1, TransactionType.EXPENSE, Decimal(amount), account.id, category.id
        )
    spent, percent, status = finance.budgets.calculate_status(
        1, category.id, month, year
    )
    assert spent == percent == Decimal(amount)
    assert status.startswith(level)
