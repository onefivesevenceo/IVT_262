from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from src.models.account import AccountType
from src.models.category import CategoryDirection
from src.models.transaction import TransactionType


class Profile(BaseModel):
    """Публичные поля профиля."""

    id: int
    username: str


class AccountView(BaseModel):
    """Счет для показа владельцу."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    account_type: AccountType
    balance: Decimal


class CategoryView(BaseModel):
    """Категория для выбора направления операции."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    direction: CategoryDirection


class TransactionView(BaseModel):
    """Запись журнала владельца."""

    model_config = ConfigDict(from_attributes=True)
    id: int
    account_id: int
    timestamp: datetime
    category_id: int | None
    to_account_id: int | None
    transaction_type: TransactionType
    amount: Decimal


class Dashboard(BaseModel):
    """Сводка личного кабинета."""

    accounts: list[AccountView]
    categories: list[CategoryView]
    history: list[TransactionView]
    total: Decimal


class BudgetStatus(BaseModel):
    """Расходы, процент освоения и индикатор лимита."""

    spent: Decimal
    percent: Decimal
    indicator: str
