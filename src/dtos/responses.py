from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from src.models.account import AccountType
from src.models.category import CategoryDirection
from src.models.transaction import TransactionType


class Profile(BaseModel):
    """Публичные поля профиля."""

    id: int = Field(description="Идентификатор записи", examples=[1])
    username: str = Field(description="Имя владельца", examples=["Иван"])


class AccountView(BaseModel):
    """Счет для показа владельцу."""

    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="Идентификатор записи", examples=[1])
    name: str = Field(description="Название", examples=["Карта"])
    account_type: AccountType = Field(description="Тип счёта", examples=["DEBIT"])
    balance: Decimal = Field(description="Остаток в рублях", examples=["950.00"])


class CategoryView(BaseModel):
    """Категория для выбора направления операции."""

    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="Идентификатор записи", examples=[1])
    name: str = Field(description="Название", examples=["Продукты"])
    direction: CategoryDirection = Field(
        description="Направление категории", examples=["EXPENSE"]
    )


class TransactionView(BaseModel):
    """Запись журнала владельца."""

    model_config = ConfigDict(from_attributes=True)
    id: int = Field(description="Идентификатор записи", examples=[1])
    account_id: int = Field(description="Номер счёта", examples=[1])
    timestamp: datetime = Field(
        description="Местное время операции", examples=["2026-12-14T12:30:00"]
    )
    category_id: int | None = Field(description="Номер категории", examples=[2])
    to_account_id: int | None = Field(description="Счёт зачисления", examples=[None, 3])
    transaction_type: TransactionType = Field(
        description="Тип записи", examples=["EXPENSE"]
    )
    amount: Decimal = Field(description="Сумма в рублях", examples=["250.00"])


class Dashboard(BaseModel):
    """Сводка личного кабинета."""

    accounts: list[AccountView] = Field(
        description="Активные счета",
        examples=[
            [{"id": 1, "name": "Карта", "account_type": "DEBIT", "balance": "950.00"}]
        ],
    )
    categories: list[CategoryView] = Field(
        description="Категории владельца",
        examples=[[{"id": 2, "name": "Продукты", "direction": "EXPENSE"}]],
    )
    history: list[TransactionView] = Field(
        description="Журнал операций",
        examples=[
            [
                {
                    "id": 1,
                    "account_id": 1,
                    "timestamp": "2026-12-14T12:30:00",
                    "category_id": 2,
                    "to_account_id": None,
                    "transaction_type": "EXPENSE",
                    "amount": "250.00",
                }
            ]
        ],
    )
    total: Decimal = Field(description="Капитал в рублях", examples=["950.00"])


class BudgetStatus(BaseModel):
    """Расходы, процент освоения и индикатор лимита."""

    spent: Decimal = Field(description="Расходы в рублях", examples=["250.00"])
    percent: Decimal = Field(description="Доля лимита в процентах", examples=["5.00"])
    indicator: str = Field(
        description="Состояние бюджета", examples=["GREEN (Штатный режим)"]
    )


class ErrorResponse(BaseModel):
    """Единая ошибка API без внутренних деталей."""

    detail: str = Field(
        description="Причина ошибки", examples=["Войдите в личный кабинет."]
    )
