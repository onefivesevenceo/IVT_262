from dataclasses import dataclass
from decimal import Decimal

from src.dtos.responses import AccountView, CategoryView, Dashboard, TransactionView
from src.models.account import AccountType
from src.models.category import CategoryDirection
from src.models.transaction import TransactionType
from src.services.account import AccountService
from src.services.budget import BudgetService
from src.services.category import CategoryService
from src.services.export import ExportService
from src.services.transaction import TransactionService


@dataclass
class DashboardFacade:
    """Фасад скрывает порядок вызовов сервисов от HTML и JSON-маршрутов.

    Сводка и демозаполнение используют одни правила в разных интерфейсах.
    """

    accounts: AccountService
    categories: CategoryService
    transactions: TransactionService
    budgets: BudgetService
    export: ExportService

    def summary(self, user_id: int) -> Dashboard:
        """Возвращает счета, категории, остаток и историю одного владельца."""
        return Dashboard(
            accounts=[
                AccountView.model_validate(a)
                for a in self.accounts.get_user_accounts(user_id)
            ],
            categories=[
                CategoryView.model_validate(c)
                for c in self.categories.get_user_categories(user_id)
            ],
            history=[
                TransactionView.model_validate(t)
                for t in self.transactions.get_history(user_id)
            ],
            total=self.accounts.calculate_total_capital(user_id),
        )

    def seed_demo(self, user_id: int) -> None:
        """Создаёт счёт и пример расхода после регистрации демопрофиля."""
        account = self.accounts.create_account(
            user_id, "На каждый день", AccountType.DEBIT, Decimal("25000")
        )
        category = self.categories.get_categories_by_direction(
            user_id, CategoryDirection.EXPENSE
        )[0]
        self.transactions.register_transaction(
            user_id, TransactionType.EXPENSE, Decimal("450"), account.id, category.id
        )
