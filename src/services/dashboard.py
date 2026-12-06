from dataclasses import dataclass

from src.dtos.responses import AccountView, CategoryView, Dashboard, TransactionView
from src.services.account import AccountService
from src.services.budget import BudgetService
from src.services.category import CategoryService
from src.services.export import ExportService
from src.services.transaction import TransactionService


@dataclass
class DashboardFacade:
    """Объединяет данные трех сервисов для страницы и JSON-сводки."""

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
