from datetime import date
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field, SecretStr, field_validator

from src.models.account import AccountType
from src.models.transaction import TransactionType


class Login(BaseModel):
    """Данные входа в личный кабинет."""

    email: EmailStr
    password: SecretStr = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def check_bytes(cls, value: SecretStr) -> SecretStr:
        """Проверяет предел bcrypt в байтах UTF-8."""
        if len(value.get_secret_value().encode()) > 72:
            raise ValueError("Пароль должен занимать до 72 байт.")
        return value


class Registration(Login):
    """Данные нового пользователя."""

    username: str = Field(min_length=1, max_length=100, pattern=r"\S")


class AccountCreate(BaseModel):
    """Параметры нового счета."""

    name: str
    account_type: AccountType = AccountType.DEBIT
    initial_balance: Decimal = Decimal("0")


class TransactionCreate(BaseModel):
    """Параметры дохода или расхода."""

    account_id: int
    category_id: int
    amount: Decimal
    tx_type: TransactionType


class TransferCreate(BaseModel):
    """Перевод между двумя своими счетами."""

    from_account_id: int
    to_account_id: int
    amount: Decimal


class BudgetPeriod(BaseModel):
    """Категория и календарный период бюджета."""

    category_id: int
    month: int
    year: int


class BudgetSet(BudgetPeriod):
    """Новый или измененный месячный лимит."""

    limit_amount: Decimal


class HistoryFilters(BaseModel):
    """Общие фильтры журнала, отмены и CSV."""

    date_from: date | None = None
    date_to: date | None = None
    account_id: int | None = Field(default=None, gt=0)
    category_id: int | None = Field(default=None, gt=0)
    tx_type: TransactionType | None = None
