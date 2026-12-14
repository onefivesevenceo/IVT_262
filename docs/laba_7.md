# Лабораторная работа № 7. Документирование CapitalTracker по OpenAPI

ИВТ-262 · Павловский И. Ю., Ларченко И. М.

## Цель и результат

Описать запросы и ответы веб-кабинета так, чтобы клиент видел допустимые
значения, примеры и причины отказа до отправки запроса. FastAPI генерирует
спецификацию из DTO и параметров маршрутов. В неё входят 14 операций API
и HTML-страница. Адреса и методы лабораторной № 5 сохранены.

## Запуск и демонстрация

Из корня проекта запустить `docker compose up --build`. После старта Uvicorn
открыть [Swagger UI](http://localhost:8000/docs),
[ReDoc](http://localhost:8000/redoc) или
[OpenAPI JSON](http://localhost:8000/openapi.json).

1. В новом приватном окне выполнить в Swagger UI `GET /api/v1/dashboard`.
   До входа ожидается 401 и строка `detail`.
2. Выполнить `POST /api/v1/demo`. Браузер сохранит HttpOnly cookie.
   Повторить запрос сводки в том же окне. Счёт содержит 24 550 рублей
   после расхода 450 рублей. Скопировать ID счёта и расходной категории.
3. Открыть `POST /api/v1/transfers` и указать один и тот же ID в обоих
   полях счёта при сумме "25.00". Ожидается 422 с пояснением про два счёта.
4. В `POST /api/v1/transactions/` выбрать INCOME с расходной категорией.
   При положительной сумме сервис вернёт 400. Проверить сводку ещё раз.
5. В `GET /api/v1/budget` указать ID расходной категории, месяц 1 и год
   2026. До установки лимита ожидается 404. Задать лимит через PUT
   для того же периода, получить 204 без тела и повторить GET для ответа 200.
6. Для демонстрации 409 дважды отправить одну регистрацию с новым email.
   После проверки выполнить `POST /api/v1/logout`.

## Выполнение требований

| № | Реализация | Где проверить |
|---|---|---|
| 1 | Field задаёт ограничения и примеры. field_validator проверяет размер пароля в байтах. model_validator сопоставляет счета и даты. | [Запросы](../src/dtos/requests.py) и [ответы](../src/dtos/responses.py) |
| 2 | На каждой операции задан response_model. JSON проверяется по DTO. Для HTML, CSV и 204 явно задано None. | [Маршруты](../src/web/routers/) |
| 3 | Пять APIRouter с тегами для авторизации, счетов, операций, бюджетов и кабинета. | [Сборка приложения](../src/web/app.py) |
| 4 | Каждая операция имеет docstring, summary и description. Поля DTO, параметры пути и фильтры содержат examples. | [Операции](../src/web/routers/transactions.py) |
| 5 | Тест запрашивает обе страницы документации и проверяет сгенерированную схему, ограничения месяца, форматы и коды. | [Тесты](../tests/test_openapi.py) |
| 6 | Проверены некорректные запросы и откат при переполнении остатка. В проверенных сценариях ответов 500 нет. | test_invalid_requests, test_balance_overflow |
| 7 | Обработчики возвращают JSON с единственным строковым полем detail. | [Обработчики](../src/web/errors.py) |
| 8 | Параметр responses перечисляет успех и ожидаемые ошибки отдельно для каждой операции. | Таблица ниже |

## Категории в API

Регистрация и демовход создают 14 расходных и 6 доходных категорий.
В `GET /api/v1/dashboard` клиент получает их в массиве `categories`.
Для операции передаётся идентификатор категории владельца, для бюджета
допустимы только категории с направлением `EXPENSE`.

## Контракт ответов

Пути API в таблице указаны относительно `/api/v1`. Главная страница
находится по абсолютному пути `/`. Авторизация использует cookie
`access_token`. Денежные суммы передаются, например, строкой "250.00".
Проверка суммы допускает до 16 целых цифр и точность до копейки.

| Метод и путь | Успех | Ошибки |
|---|---|---|
| `POST /register` | 201 · Профиль создан | 400, 409, 422, 503 |
| `POST /login` | 200 · Вход выполнен | 400, 401, 422, 503 |
| `POST /demo` | 200 · Демопрофиль создан | 409, 503 |
| `POST /logout` | 204 · Cookie удалена | — |
| `POST /accounts` | 201 · Счёт создан | 400, 401, 403, 409, 422, 503 |
| `POST /accounts/{account_id}/archive` | 204 · Счёт архивирован | 401, 403, 404, 409, 422, 503 |
| `POST /transactions/` | 201 · Операция проведена | 400, 401, 403, 404, 409, 422, 503 |
| `GET /transactions/` | 200 · Выбранные операции | 401, 403, 404, 422, 503 |
| `POST /transfers` | 201 · Перевод выполнен | 400, 401, 403, 404, 409, 422, 503 |
| `GET /transactions/export` | 200 · Файл CSV | 401, 403, 404, 422, 503 |
| `DELETE /transactions/{transaction_id}` | 204 · Операция отменена | 400, 401, 403, 404, 409, 422, 503 |
| `PUT /budget` | 204 · Лимит сохранён | 400, 401, 403, 404, 409, 422, 503 |
| `GET /budget` | 200 · Состояние бюджета | 401, 403, 404, 422, 503 |
| `GET /` | 200 · Кабинет или форма входа | 503 |
| `GET /dashboard` | 200 · Сводка владельца | 401, 503 |

Пример ответа при неустановленном лимите (404)

```json
{"detail": "Бюджетный лимит на указанный период не установлен."}
```

Код 422 означает ошибку входных полей, 400 используется при нарушении
правил операции или выходе остатка за диапазон БД. Код 401 требует входа,
403 защищает чужие счета и категории, 404 обозначает отсутствие
счёта, категории, лимита или операции в выборке. Повторный email вызывает конфликт 409.
При недоступности БД предусмотрен 503. Внутренние сообщения SQL клиенту
не передаются. При исключении контекст сессии откатывает изменения.

## Проверки

Запуск из корня с отдельной базой PostgreSQL `capitaltracker_test`.
Для подготовки тестовой базы см. раздел 8.1 в [AGENTS.md](../AGENTS.md).

| Команда | Результат |
|---|---|
| `uv run ruff check src migrations tests` | Замечаний нет |
| `uv run ruff format --check src migrations tests` | 55 файлов отформатированы |
| `uv run mypy src migrations tests` | 55 файлов без ошибок |
| `uv run pytest -q --tb=short` | 122 теста прошли, одно предупреждение |
| `uv build` | Собраны исходный архив и wheel |

Starlette предупреждает о будущем прекращении поддержки httpx в TestClient.
Страницы документации проверены HTTP-запросами через TestClient.
Дополнительно после запуска Compose в браузере проверены пять групп Swagger UI,
загрузка ReDoc и вход в демопрофиль. При расходе 450 ₽ и лимите 500 ₽
кабинет показал 90% и статус YELLOW. После выхода открылась форма входа.

## Листинги

### `src/dtos/requests.py`

```python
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
```

### `src/dtos/responses.py`

```python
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
```

### `src/web/app.py`

```python
from fastapi import FastAPI

from src.web.dependencies import get_session as get_session
from src.web.errors import register_handlers
from src.web.routers import accounts, auth, budgets, dashboard, transactions

app = FastAPI(
    title="CapitalTracker",
    version="1.0.0",
    description="Для доступа выполните вход или откройте демоверсию.",
)
register_handlers(app)
for router in (
    auth.router,
    accounts.router,
    transactions.router,
    budgets.router,
    dashboard.router,
):
    app.include_router(router)
```

### `src/web/dependencies.py`

```python
import os
import secrets
from collections.abc import Iterator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import APIKeyCookie
from sqlalchemy.orm import Session

from src.assembly import build_finance
from src.database.session import SessionFactory
from src.repositories.category import SQLAlchemyCategoryRepository
from src.repositories.user import SQLAlchemyUserRepository
from src.services.auth import AuthService
from src.services.category import CategoryService
from src.services.dashboard import DashboardFacade

secret = os.environ.get("JWT_SECRET") or secrets.token_urlsafe(48)


def get_session() -> Iterator[Session]:
    """Фиксирует изменения запроса до отправки ответа."""
    with SessionFactory.begin() as session:
        yield session


Db = Annotated[Session, Depends(get_session, scope="function")]


def get_facade(db: Db) -> DashboardFacade:
    """Передаёт сессию запроса общей сборке финансовых сервисов."""
    return build_finance(db)


def auth_service(db: Db) -> AuthService:
    """Собирает сервис учетных записей."""
    return AuthService(
        SQLAlchemyUserRepository(db), CategoryService(SQLAlchemyCategoryRepository(db))
    )


session_cookie = APIKeyCookie(
    name="access_token",
    auto_error=False,
    description="Cookie устанавливается при входе или запуске демоверсии.",
)


def current_user(token: Annotated[str | None, Depends(session_cookie)]) -> int:
    """Получает владельца из подписанного токена с проверкой срока."""
    try:
        claims = jwt.decode(
            token or "",
            secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as err:
        raise HTTPException(401, "Войдите в личный кабинет.") from err


Owner = Annotated[int, Depends(current_user)]
Auth = Annotated[AuthService, Depends(auth_service)]


def writing_owner(owner: Owner, auth: Auth) -> int:
    """Сериализует веб-записи владельца до чтения остатков сервисом."""
    auth.lock_profile(owner)
    return owner


WritingOwner = Annotated[int, Depends(writing_owner)]
Finance = Annotated[DashboardFacade, Depends(get_facade)]
```

### `src/web/errors.py`

```python
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DataError, IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException

from src.dtos.responses import ErrorResponse
from src.services.budget import BudgetNotFoundError
from src.services.errors import ResourceNotFoundError

MESSAGES = {
    400: "Ошибочные данные или нарушение правил операции.",
    401: "Требуется вход или неверны учётные данные.",
    403: "Нет доступа к запрошенным данным.",
    404: "Запись не найдена.",
    409: "Запись конфликтует с существующими данными.",
    422: "Проверьте поля запроса и допустимые значения.",
    503: "Хранилище временно недоступно.",
}


def responses(
    status: int, success: str, *errors: int, media_type: str | None = None
) -> dict[int | str, dict[str, Any]]:
    """Описывает успех и ошибки конкретной операции в OpenAPI."""
    result: dict[int | str, dict[str, Any]] = {status: {"description": success}}
    if media_type:
        schema = {"type": "string"}
        if media_type == "text/csv":
            schema["format"] = "binary"
        result[status]["content"] = {media_type: {"schema": schema}}
    for code in errors:
        result[code] = {
            "description": MESSAGES[code],
            "model": ErrorResponse,
            "content": {"application/json": {"example": {"detail": MESSAGES[code]}}},
        }
    return result


def error(status: int, detail: str) -> JSONResponse:
    """Формирует ответ без тела запроса и технических подробностей."""
    return JSONResponse(ErrorResponse(detail=detail).model_dump(), status_code=status)


def register_handlers(app: FastAPI) -> None:
    """Устанавливает общие обработчики для всех маршрутов."""

    @app.exception_handler(RequestValidationError)
    def validation(request: Request, exc: RequestValidationError) -> JSONResponse:
        """Объясняет первую ошибку без вывода секретных полей."""
        issue = exc.errors()[0]
        field = ".".join(map(str, issue["loc"]))
        message = {
            "less_than_equal": f"Максимум — {issue.get('ctx', {}).get('le')}.",
            "greater_than_equal": f"Минимум — {issue.get('ctx', {}).get('ge')}.",
            "decimal_max_digits": "Допустимо не более 18 цифр.",
            "finite_number": "Введите конечное число.",
            "int_parsing": "Введите целое число.",
            "string_too_short": "Введено слишком мало символов.",
            "string_too_long": "Превышена допустимая длина.",
            "missing": "Обязательное поле отсутствует.",
            "json_invalid": "Некорректный JSON.",
            "greater_than": "Значение должно быть положительным.",
            "decimal_max_places": "Допустимо не более двух знаков после запятой.",
            "string_pattern_mismatch": "Введите непустое название.",
        }.get(issue["type"], MESSAGES[422])
        reason = issue.get("ctx", {}).get("error")
        if isinstance(reason, ValueError):
            message = str(reason)
        return error(422, f"{field} — {message}")

    @app.exception_handler(HTTPException)
    def http(request: Request, exc: HTTPException) -> JSONResponse:
        """Сохраняет код и заголовки HTTP-ошибки."""
        detail = {
            "There was an error parsing the body": "Не удалось прочитать тело запроса.",
            "Not Found": "Маршрут не найден.",
            "Method Not Allowed": "Метод не поддерживается.",
        }.get(exc.detail, exc.detail)
        response = error(exc.status_code, detail)
        if exc.headers:
            response.headers.update(exc.headers)
        return response

    @app.exception_handler(PermissionError)
    def forbidden(request: Request, exc: PermissionError) -> JSONResponse:
        """Сообщает об отсутствии доступа к ресурсу."""
        return error(404 if isinstance(exc, ResourceNotFoundError) else 403, str(exc))

    @app.exception_handler(ValueError)
    def invalid(request: Request, exc: ValueError) -> JSONResponse:
        """Различает отсутствие лимита и нарушение бизнес-правил."""
        return error(404 if isinstance(exc, BudgetNotFoundError) else 400, str(exc))

    @app.exception_handler(SQLAlchemyError)
    def database(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        """Обрабатывает ошибки хранилища после отката транзакции."""
        if isinstance(exc, IntegrityError):
            return error(409, MESSAGES[409])
        if isinstance(exc, DataError):
            return error(400, "Значение выходит за допустимые границы.")
        return error(503, MESSAGES[503])
```

### `src/web/routers/accounts.py`

```python
from typing import Annotated

from fastapi import APIRouter, Response
from fastapi import Path as PathParam

from src.dtos.requests import AccountCreate, Identifier
from src.dtos.responses import AccountView
from src.web.dependencies import Finance, WritingOwner
from src.web.errors import responses

router = APIRouter(tags=["Счета"])


@router.post(
    "/api/v1/accounts",
    response_model=AccountView,
    status_code=201,
    summary="Создать счёт",
    description="Открывает счёт. Начальный остаток может быть отрицательным.",
    responses=responses(201, "Счёт создан", 400, 401, 403, 409, 422, 503),
)
def add_account(
    data: AccountCreate, owner: WritingOwner, finance: Finance
) -> AccountView:
    """Создает счет в текущем кабинете."""
    return AccountView.model_validate(
        finance.accounts.create_account(
            owner, data.name, data.account_type, data.initial_balance
        )
    )


@router.post(
    "/api/v1/accounts/{account_id}/archive",
    status_code=204,
    response_model=None,
    summary="Архивировать счёт",
    description="Исключает счёт из капитала и сохраняет историю.",
    responses=responses(204, "Счёт архивирован", 401, 403, 404, 409, 422, 503),
)
def archive(
    account_id: Annotated[
        Identifier, PathParam(description="Номер счёта", examples=[1])
    ],
    owner: WritingOwner,
    finance: Finance,
) -> Response:
    """Архивирует счет владельца с сохранением журнала."""
    finance.accounts.archive_account(account_id, owner)
    return Response(status_code=204)
```

### `src/web/routers/auth.py`

```python
import secrets
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy.exc import IntegrityError

from src.dtos.requests import Login, Registration
from src.dtos.responses import Profile
from src.models.user import User
from src.web.dependencies import Auth, Finance, secret
from src.web.errors import responses

router = APIRouter(tags=["Авторизация"])


@router.post(
    "/api/v1/register",
    response_model=Profile,
    status_code=201,
    summary="Зарегистрироваться",
    description="Создаёт профиль с 14 категориями расходов и 6 категориями доходов.",
    responses=responses(201, "Профиль создан", 400, 409, 422, 503),
)
def register(data: Registration, auth: Auth) -> Profile:
    """Создает личный профиль и начальные категории."""
    try:
        user = auth.register(
            data.username, data.email, data.password.get_secret_value()
        )
    except IntegrityError as err:
        raise HTTPException(409, "Не удалось создать профиль с этим email.") from err
    return Profile(id=user.id, username=user.username)


@router.post(
    "/api/v1/login",
    response_model=Profile,
    summary="Войти",
    description="Устанавливает HttpOnly cookie access_token на 30 дней.",
    responses=responses(200, "Вход выполнен", 400, 401, 422, 503),
)
def login(data: Login, auth: Auth, response: Response, request: Request) -> Profile:
    """Проверяет пароль и открывает личный кабинет."""
    user = auth.login(data.email, data.password.get_secret_value())
    if not user:
        raise HTTPException(401, "Неверный email или пароль.")
    return sign_in(user, response, request)


@router.post(
    "/api/v1/demo",
    response_model=Profile,
    summary="Открыть демоверсию",
    description=(
        "Создаёт отдельный профиль со счётом и расходом, устанавливает cookie."
    ),
    responses=responses(200, "Демопрофиль создан", 409, 503),
)
def demo(auth: Auth, finance: Finance, response: Response, request: Request) -> Profile:
    """Создает отдельный кабинет с учебными данными и открывает его."""
    user = auth.register(
        "Демо", f"{secrets.token_hex(16)}@demo.invalid", secrets.token_urlsafe(32)
    )
    finance.seed_demo(user.id)
    return sign_in(user, response, request)


def sign_in(user: User, response: Response, request: Request) -> Profile:
    """Сохраняет вход на устройстве на тридцать дней."""
    lifetime = timedelta(days=30)
    token = jwt.encode(
        {"sub": str(user.id), "exp": datetime.now(UTC) + lifetime},
        secret,
        algorithm="HS256",
    )
    response.set_cookie(
        "access_token",
        token,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
        max_age=int(lifetime.total_seconds()),
    )
    return Profile(id=user.id, username=user.username)


@router.post(
    "/api/v1/logout",
    status_code=204,
    response_model=None,
    summary="Выйти",
    description="Удаляет cookie входа на текущем устройстве.",
    responses=responses(204, "Cookie удалена"),
)
def logout() -> Response:
    """Удаляет токен браузера."""
    response = Response(status_code=204)
    response.delete_cookie("access_token")
    return response
```

### `src/web/routers/budgets.py`

```python
from typing import Annotated

from fastapi import APIRouter, Query, Response

from src.dtos.requests import BudgetPeriod, BudgetSet
from src.dtos.responses import BudgetStatus
from src.web.dependencies import Finance, Owner, WritingOwner
from src.web.errors import responses

router = APIRouter(tags=["Бюджеты"])


@router.put(
    "/api/v1/budget",
    status_code=204,
    response_model=None,
    summary="Установить лимит",
    description="Создаёт или заменяет лимит расходной категории на месяц.",
    responses=responses(204, "Лимит сохранён", 400, 401, 403, 404, 409, 422, 503),
)
def set_budget(data: BudgetSet, owner: WritingOwner, finance: Finance) -> Response:
    """Устанавливает лимит категории на месяц."""
    finance.budgets.set_budget(
        owner, data.category_id, data.month, data.year, data.limit_amount
    )
    return Response(status_code=204)


@router.get(
    "/api/v1/budget",
    response_model=BudgetStatus,
    summary="Проверить бюджет",
    description=(
        "Возвращает расходы, процент и индикатор за месяц с установленным лимитом."
    ),
    responses=responses(200, "Состояние бюджета", 401, 403, 404, 422, 503),
)
def budget_status(
    period: Annotated[BudgetPeriod, Query()], owner: Owner, finance: Finance
) -> BudgetStatus:
    """Возвращает освоение лимита за запрошенный месяц."""
    spent, percent, indicator = finance.budgets.calculate_status(
        owner, period.category_id, period.month, period.year
    )
    return BudgetStatus(spent=spent, percent=percent, indicator=indicator)
```

### `src/web/routers/dashboard.py`

```python
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.templating import Jinja2Templates

from src.dtos.responses import Dashboard
from src.web.dependencies import Finance, Owner, current_user
from src.web.errors import responses

router = APIRouter(tags=["Личный кабинет"])
templates = Jinja2Templates(directory=Path(__file__).parents[1] / "templates")


@router.get(
    "/",
    response_class=Response,
    response_model=None,
    summary="Открыть кабинет",
    description="Показывает форму входа или сводку владельца в HTML.",
    responses=responses(200, "Кабинет или форма входа", 503, media_type="text/html"),
)
def home(request: Request, finance: Finance) -> Response:
    """Рисует форму входа или кабинет текущего владельца."""
    try:
        owner = current_user(request.cookies.get("access_token"))
    except HTTPException:
        summary = None
    else:
        summary = finance.summary(owner)
    return templates.TemplateResponse(
        request=request, name="index.html", context={"summary": summary}
    )


@router.get(
    "/api/v1/dashboard",
    response_model=Dashboard,
    summary="Получить сводку",
    description="Возвращает активные счета, категории, журнал и сумму остатков.",
    responses=responses(200, "Сводка владельца", 401, 503),
)
def dashboard(owner: Owner, finance: Finance) -> Dashboard:
    """Возвращает сводку авторизованного владельца."""
    return finance.summary(owner)
```

### `src/web/routers/transactions.py`

```python
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi import Path as PathParam

from src.dtos.requests import (
    HistoryFilters,
    Identifier,
    TransactionCreate,
    TransferCreate,
)
from src.dtos.responses import TransactionView
from src.models.transaction import Transaction
from src.web.dependencies import Finance, Owner, WritingOwner
from src.web.errors import responses

router = APIRouter(tags=["Операции"])

Filters = Annotated[HistoryFilters, Query()]


def selected(owner: Owner, finance: Finance, filters: Filters) -> list[Transaction]:
    """Применяет одинаковую выборку для просмотра, отмены и скачивания."""
    return finance.transactions.get_history(
        owner,
        date_from=filters.date_from,
        date_to=filters.date_to,
        account_id=filters.account_id,
        category_id=filters.category_id,
        tx_type=filters.tx_type,
    )


Selection = Annotated[list[Transaction], Depends(selected)]


@router.post(
    "/api/v1/transactions/",
    response_model=TransactionView,
    status_code=201,
    summary="Записать доход или расход",
    description=(
        "Меняет баланс активного счёта. Категория должна соответствовать типу операции."
    ),
    responses=responses(201, "Операция проведена", 400, 401, 403, 404, 409, 422, 503),
)
def add_transaction(
    data: TransactionCreate, owner: WritingOwner, finance: Finance
) -> TransactionView:
    """Проводит доход или расход и обновляет баланс."""
    return TransactionView.model_validate(
        finance.transactions.register_transaction(
            owner, data.tx_type, data.amount, data.account_id, data.category_id
        )
    )


@router.post(
    "/api/v1/transfers",
    response_model=TransactionView,
    status_code=201,
    summary="Перевести деньги",
    description="Перемещает сумму между разными активными счетами владельца.",
    responses=responses(201, "Перевод выполнен", 400, 401, 403, 404, 409, 422, 503),
)
def transfer(
    data: TransferCreate, owner: WritingOwner, finance: Finance
) -> TransactionView:
    """Переводит деньги и записывает перевод в журнал."""
    return TransactionView.model_validate(
        finance.transactions.make_transfer(
            owner, data.from_account_id, data.to_account_id, data.amount
        )
    )


@router.get(
    "/api/v1/transactions/",
    response_model=list[TransactionView],
    summary="Получить журнал",
    description=("Применяет все фильтры. Даты включены, счёт может быть получателем."),
    responses=responses(200, "Выбранные операции", 401, 403, 404, 422, 503),
)
def history(rows: Selection) -> list[TransactionView]:
    """Показывает журнал по выбранным фильтрам."""
    return [TransactionView.model_validate(row) for row in rows]


@router.get(
    "/api/v1/transactions/export",
    response_class=Response,
    response_model=None,
    summary="Скачать журнал",
    description="Выгружает выбранные операции в CSV с BOM и разделителем «;».",
    responses=responses(
        200, "Файл CSV", 401, 403, 404, 422, 503, media_type="text/csv"
    ),
)
def export(owner: Owner, finance: Finance, rows: Selection) -> Response:
    """Отдает выбранные записи в файле CSV."""
    return Response(
        finance.export.export_to_csv(owner, rows),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="transactions_export.csv"'
        },
    )


@router.delete(
    "/api/v1/transactions/{transaction_id}",
    status_code=204,
    response_model=None,
    summary="Отменить операцию",
    description="Удаляет запись из выбранного журнала и восстанавливает остатки.",
    responses=responses(204, "Операция отменена", 400, 401, 403, 404, 409, 422, 503),
)
def cancel(
    transaction_id: Annotated[
        Identifier, PathParam(description="Номер операции", examples=[5])
    ],
    owner: WritingOwner,
    finance: Finance,
    rows: Selection,
) -> Response:
    """Отменяет только операцию из текущей выборки с восстановлением остатков."""
    if not any(row.id == transaction_id for row in rows):
        raise HTTPException(404, "Операции нет в выбранном журнале.")
    finance.transactions.delete_transaction(transaction_id, owner)
    return Response(status_code=204)
```

### `tests/test_openapi.py`

```python
"""Проверки документации и ответов на некорректные запросы."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from httpx import Response
from sqlalchemy.orm import Session

from src.web.app import app, get_session


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    """Ограничивает каждый запрос вложенной транзакцией тестовой базы."""

    def database() -> Iterator[Session]:
        """Откатывает изменения ошибочного запроса."""
        with session.begin_nested():
            yield session

    app.dependency_overrides[get_session] = database
    try:
        with TestClient(app, raise_server_exceptions=False) as connection:
            yield connection
    finally:
        del app.dependency_overrides[get_session]


def check_error(response: Response, code: int) -> None:
    """Сверяет код и формат сообщения с DTO ошибки."""
    assert response.status_code == code, response.text
    data = response.json()
    assert set(data) == {"detail"}
    assert isinstance(data["detail"], str) and data["detail"].strip()


def test_documentation() -> None:
    """Сверяет документацию всех операций и типы содержимого."""
    with TestClient(app) as browser:
        for page in ["/docs", "/redoc"]:
            response = browser.get(page)
            assert response.status_code == 200
            assert "/openapi.json" in response.text
        schema = browser.get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["APIKeyCookie"]["in"] == "cookie"
    for model in schema["components"]["schemas"].values():
        for field in model.get("properties", {}).values():
            assert field["examples"] and field["description"]
    paths = schema["paths"]
    assert sum(map(len, paths.values())) == 15
    for path, methods in paths.items():
        for operation in methods.values():
            assert (
                operation["tags"] and operation["summary"] and operation["description"]
            )
            for parameter in operation.get("parameters", []):
                assert parameter["schema"]["examples"] and parameter["description"]
            responses = operation["responses"]
            assert len([code for code in responses if code.startswith("2")]) == 1
            for code, spec in responses.items():
                assert spec["description"]
                if code == "204":
                    assert "content" not in spec
                elif int(code) >= 400:
                    assert set(spec["content"]) == {"application/json"}
                    model = spec["content"]["application/json"]["schema"]
                    assert model["$ref"] == "#/components/schemas/ErrorResponse"
                elif path == "/":
                    assert set(spec["content"]) == {"text/html"}
                elif path.endswith("/export"):
                    assert set(spec["content"]) == {"text/csv"}
                else:
                    assert "schema" in spec["content"]["application/json"]
    period = paths["/api/v1/budget"]["get"]["parameters"]
    month = next(p["schema"] for p in period if p["name"] == "month")
    assert (month["minimum"], month["maximum"]) == (1, 12)


def test_invalid_requests(client: TestClient) -> None:
    """Проверяет доступ, ошибки полей, диапазоны и связи между полями."""
    check_error(client.get("/api/v1/dashboard"), 401)
    check_error(
        client.post(
            "/api/v1/register",
            content="{",
            headers={"Content-Type": "application/json"},
        ),
        422,
    )
    assert client.post("/api/v1/demo").status_code == 200
    summary = client.get("/api/v1/dashboard").json()
    account = summary["accounts"][0]["id"]
    category = summary["history"][0]["category_id"]
    period = {"category_id": category, "month": 1, "year": 2026}
    check_error(client.get("/api/v1/budget", params=period), 404)
    check_error(client.get("/api/v1/budget", params={**period, "month": 13}), 422)
    check_error(client.delete("/api/v1/transactions/2147483648"), 422)
    check_error(
        client.get(
            "/api/v1/transactions/",
            params={"date_from": "2026-02-01", "date_to": "2026-01-31"},
        ),
        422,
    )
    for value in ["NaN", "Infinity", "0.001", "10000000000000000"]:
        check_error(
            client.post(
                "/api/v1/accounts", json={"name": "Карта", "initial_balance": value}
            ),
            422,
        )
    check_error(client.post("/api/v1/accounts", json={"name": "a\x00b"}), 422)
    transfer = {"from_account_id": account, "to_account_id": account, "amount": "25"}
    check_error(client.post("/api/v1/transfers", json=transfer), 422)
    operation = {
        "account_id": account,
        "category_id": category,
        "tx_type": "INCOME",
        "amount": "25",
    }
    check_error(client.post("/api/v1/transactions/", json=operation), 400)
    assert client.get("/api/v1/dashboard").json() == summary


def test_registration_conflict(client: TestClient) -> None:
    """Проверяет конфликт email и возможность входа после отката."""
    data = {"email": "openapi@example.com", "password": "example-password"}
    profile = {**data, "username": "Иван"}
    assert client.post("/api/v1/register", json=profile).status_code == 201
    check_error(client.post("/api/v1/register", json=profile), 409)
    assert client.post("/api/v1/login", json=data).status_code == 200


def test_balance_overflow(client: TestClient) -> None:
    """Проверяет ответ при переполнении остатка и откат записи PostgreSQL."""
    assert client.post("/api/v1/demo").status_code == 200
    before = client.get("/api/v1/dashboard").json()
    income = next(
        item for item in before["categories"] if item["direction"] == "INCOME"
    )
    data = {
        "account_id": before["accounts"][0]["id"],
        "category_id": income["id"],
        "tx_type": "INCOME",
        "amount": "9999999999999999.99",
    }
    check_error(client.post("/api/v1/transactions/", json=data), 400)
    assert client.get("/api/v1/dashboard").json() == before


def test_missing_resources(client: TestClient) -> None:
    """Проверяет отсутствие ресурса для пути, тела и фильтров журнала."""
    assert client.post("/api/v1/demo").status_code == 200
    missing = 2147483647
    check_error(client.post(f"/api/v1/accounts/{missing}/archive"), 404)
    check_error(
        client.put(
            "/api/v1/budget",
            json={
                "category_id": missing,
                "month": 1,
                "year": 2026,
                "limit_amount": "100",
            },
        ),
        404,
    )
    for path in ["/api/v1/transactions/", "/api/v1/transactions/export"]:
        check_error(client.get(path, params={"account_id": missing}), 404)
        check_error(client.get(path, params={"category_id": missing}), 404)
```
