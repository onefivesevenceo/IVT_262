from datetime import date
from decimal import Decimal
from typing import Annotated, Literal, Self

from pydantic import (
    BaseModel,
    EmailStr,
    Field,
    SecretStr,
    field_validator,
    model_validator,
)

from src.models.account import AccountType
from src.models.transaction import TransactionType

Identifier = Annotated[int, Field(gt=0, le=2147483647)]


class Login(BaseModel):
    """Данные входа в личный кабинет."""

    email: EmailStr = Field(
        description="Адрес для входа", examples=["ivan@example.com"]
    )
    password: SecretStr = Field(
        min_length=8,
        max_length=72,
        description="Пароль до 72 байт UTF-8",
        examples=["demo-password"],
    )

    @field_validator("password")
    @classmethod
    def check_bytes(cls, value: SecretStr) -> SecretStr:
        """Проверяет предел bcrypt в байтах UTF-8."""
        if len(value.get_secret_value().encode()) > 72:
            raise ValueError("Пароль должен занимать до 72 байт.")
        return value


class Registration(Login):
    """Данные нового пользователя."""

    username: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[^\x00]*[^\s\x00][^\x00]*$",
        description="Имя владельца",
        examples=["Иван"],
    )


class AccountCreate(BaseModel):
    """Параметры нового счета."""

    name: str = Field(
        min_length=1,
        max_length=100,
        pattern=r"^[^\x00]*[^\s\x00][^\x00]*$",
        description="Название",
        examples=["Карта"],
    )
    account_type: AccountType = Field(
        default=AccountType.DEBIT, description="Тип счёта", examples=["DEBIT"]
    )
    initial_balance: Decimal = Field(
        default=Decimal("0"),
        max_digits=18,
        decimal_places=2,
        description="Остаток в рублях, до 16 целых цифр и 2 дробных",
        examples=["1200.00"],
    )


class TransactionCreate(BaseModel):
    """Параметры дохода или расхода."""

    account_id: Identifier = Field(description="Номер счёта", examples=[1])
    category_id: Identifier = Field(description="Номер категории", examples=[2])
    amount: Decimal = Field(
        max_digits=18,
        decimal_places=2,
        gt=0,
        description="Положительная сумма в рублях, до 16 целых цифр и 2 дробных",
        examples=["250.00"],
    )
    tx_type: Literal[TransactionType.INCOME, TransactionType.EXPENSE] = Field(
        description="Тип операции", examples=["EXPENSE"]
    )


class TransferCreate(BaseModel):
    """Перевод между двумя своими счетами."""

    from_account_id: Identifier = Field(description="Счёт списания", examples=[1])
    to_account_id: Identifier = Field(description="Счёт зачисления", examples=[3])
    amount: Decimal = Field(
        max_digits=18,
        decimal_places=2,
        gt=0,
        description="Положительная сумма в рублях, до 16 целых цифр и 2 дробных",
        examples=["250.00"],
    )

    @model_validator(mode="after")
    def different_accounts(self) -> Self:
        """Исключает перевод на исходный счёт."""
        if self.from_account_id == self.to_account_id:
            raise ValueError("Для перевода нужны два разных счёта.")
        return self


class BudgetPeriod(BaseModel):
    """Категория и календарный период бюджета."""

    category_id: Identifier = Field(description="Номер категории", examples=[2])
    month: int = Field(ge=1, le=12, description="Месяц", examples=[12])
    year: int = Field(ge=1970, le=2100, description="Год", examples=[2026])


class BudgetSet(BudgetPeriod):
    """Новый или измененный месячный лимит."""

    limit_amount: Decimal = Field(
        max_digits=18,
        decimal_places=2,
        gt=0,
        description="Положительный лимит в рублях, до 16 целых цифр и 2 дробных",
        examples=["5000.00"],
    )


class HistoryFilters(BaseModel):
    """Общие фильтры журнала, отмены и CSV."""

    date_from: date | None = Field(
        default=None, description="Первая дата включительно", examples=["2026-12-01"]
    )
    date_to: date | None = Field(
        default=None, description="Последняя дата включительно", examples=["2026-12-31"]
    )
    account_id: Identifier | None = Field(
        default=None, description="Номер счёта", examples=[1]
    )
    category_id: Identifier | None = Field(
        default=None, description="Номер категории", examples=[2]
    )
    tx_type: TransactionType | None = Field(
        default=None, description="Тип операции", examples=["EXPENSE"]
    )

    @model_validator(mode="after")
    def ordered_dates(self) -> Self:
        """Проверяет последовательность дат выборки."""
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("Начальная дата не может быть позже конечной.")
        return self
