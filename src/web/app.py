import os
import secrets
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Annotated

import jwt
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.database.models import UserORM
from src.database.session import SessionFactory
from src.dtos.requests import (
    AccountCreate,
    BudgetPeriod,
    BudgetSet,
    HistoryFilters,
    Login,
    Registration,
    TransactionCreate,
    TransferCreate,
)
from src.dtos.responses import (
    AccountView,
    BudgetStatus,
    Dashboard,
    Profile,
    TransactionView,
)
from src.models.account import AccountType
from src.models.category import CategoryDirection
from src.models.transaction import Transaction, TransactionType
from src.models.user import User
from src.repositories.account import SQLAlchemyAccountRepository
from src.repositories.budget import SQLAlchemyBudgetRepository
from src.repositories.category import SQLAlchemyCategoryRepository
from src.repositories.transaction import SQLAlchemyTransactionRepository
from src.repositories.user import SQLAlchemyUserRepository
from src.services.account import AccountService
from src.services.auth import AuthService
from src.services.budget import BudgetService
from src.services.category import CategoryService
from src.services.dashboard import DashboardFacade
from src.services.export import ExportService
from src.services.transaction import TransactionService

app = FastAPI(title="CapitalTracker")
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
secret = os.environ.get("JWT_SECRET") or secrets.token_urlsafe(48)


def get_session() -> Iterator[Session]:
    """Фиксирует изменения запроса до отправки ответа."""
    with SessionFactory.begin() as session:
        yield session


Db = Annotated[Session, Depends(get_session, scope="function")]


def get_facade(db: Db) -> DashboardFacade:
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


def auth_service(db: Db) -> AuthService:
    """Собирает сервис учетных записей."""
    return AuthService(
        SQLAlchemyUserRepository(db), CategoryService(SQLAlchemyCategoryRepository(db))
    )


def current_user(request: Request) -> int:
    """Получает владельца из подписанного токена с проверкой срока."""
    try:
        claims = jwt.decode(
            request.cookies.get("access_token", ""),
            secret,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]},
        )
        return int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError) as err:
        raise HTTPException(401, "Войдите в личный кабинет.") from err


Owner = Annotated[int, Depends(current_user)]


def writing_owner(owner: Owner, db: Db) -> int:
    """Сериализует веб-записи владельца до чтения остатков сервисом."""
    db.execute(select(UserORM.id).where(UserORM.id == owner).with_for_update())
    return owner


WritingOwner = Annotated[int, Depends(writing_owner)]
Finance = Annotated[DashboardFacade, Depends(get_facade)]
Auth = Annotated[AuthService, Depends(auth_service)]


@app.exception_handler(PermissionError)
def forbidden(request: Request, exc: PermissionError) -> JSONResponse:
    """Сообщает об отсутствии доступа к ресурсу."""
    return JSONResponse({"detail": str(exc)}, status_code=403)


@app.exception_handler(ValueError)
def invalid(request: Request, exc: ValueError) -> JSONResponse:
    """Возвращает ошибку бизнес-правила."""
    return JSONResponse({"detail": str(exc)}, status_code=422)


@app.post("/api/v1/register", response_model=Profile, status_code=201)
def register(data: Registration, auth: Auth) -> Profile:
    """Создает личный профиль и начальные категории."""
    try:
        user = auth.register(
            data.username, data.email, data.password.get_secret_value()
        )
    except IntegrityError as err:
        raise HTTPException(409, "Не удалось создать профиль с этим email.") from err
    return Profile(id=user.id, username=user.username)


@app.post("/api/v1/login", response_model=Profile)
def login(data: Login, auth: Auth, response: Response, request: Request) -> Profile:
    """Проверяет пароль и открывает личный кабинет."""
    user = auth.login(data.email, data.password.get_secret_value())
    if not user:
        raise HTTPException(401, "Неверный email или пароль.")
    return sign_in(user, response, request)


@app.post("/api/v1/demo", response_model=Profile)
def demo(auth: Auth, finance: Finance, response: Response, request: Request) -> Profile:
    """Создает отдельный кабинет с учебными данными и открывает его."""
    user = auth.register(
        "Демо", f"{secrets.token_hex(16)}@demo.invalid", secrets.token_urlsafe(32)
    )
    account = finance.accounts.create_account(
        user.id, "На каждый день", AccountType.DEBIT, Decimal("25000")
    )
    category = finance.categories.get_categories_by_direction(
        user.id, CategoryDirection.EXPENSE
    )[0]
    finance.transactions.register_transaction(
        user.id, TransactionType.EXPENSE, Decimal("450"), account.id, category.id
    )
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


@app.post("/api/v1/logout", status_code=204)
def logout() -> Response:
    """Удаляет токен браузера."""
    response = Response(status_code=204)
    response.delete_cookie("access_token")
    return response


@app.get("/api/v1/dashboard", response_model=Dashboard)
def dashboard(owner: Owner, finance: Finance) -> Dashboard:
    """Возвращает сводку авторизованного владельца."""
    return finance.summary(owner)


@app.post("/api/v1/accounts", response_model=AccountView, status_code=201)
def add_account(data: AccountCreate, owner: Owner, finance: Finance) -> AccountView:
    """Создает счет в текущем кабинете."""
    return AccountView.model_validate(
        finance.accounts.create_account(
            owner, data.name, data.account_type, data.initial_balance
        )
    )


@app.post("/api/v1/transactions/", response_model=TransactionView, status_code=201)
def add_transaction(
    data: TransactionCreate, owner: WritingOwner, finance: Finance
) -> TransactionView:
    """Проводит доход или расход и обновляет баланс."""
    return TransactionView.model_validate(
        finance.transactions.register_transaction(
            owner, data.tx_type, data.amount, data.account_id, data.category_id
        )
    )


@app.get("/", response_class=HTMLResponse)
def home(request: Request, finance: Finance) -> Response:
    """Рисует форму входа или кабинет текущего владельца."""
    try:
        owner = current_user(request)
    except HTTPException:
        summary = None
    else:
        summary = finance.summary(owner)
    return templates.TemplateResponse(
        request=request, name="index.html", context={"summary": summary}
    )


@app.post("/api/v1/transfers", response_model=TransactionView, status_code=201)
def transfer(
    data: TransferCreate, owner: WritingOwner, finance: Finance
) -> TransactionView:
    """Переводит деньги и записывает перевод в журнал."""
    return TransactionView.model_validate(
        finance.transactions.make_transfer(
            owner, data.from_account_id, data.to_account_id, data.amount
        )
    )


@app.post("/api/v1/accounts/{account_id}/archive", status_code=204)
def archive(account_id: int, owner: WritingOwner, finance: Finance) -> Response:
    """Архивирует счет владельца с сохранением журнала."""
    finance.accounts.archive_account(account_id, owner)
    return Response(status_code=204)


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


@app.get("/api/v1/transactions/", response_model=list[TransactionView])
def history(rows: Selection) -> list[TransactionView]:
    """Показывает журнал по выбранным фильтрам."""
    return [TransactionView.model_validate(row) for row in rows]


@app.get("/api/v1/transactions/export", response_class=Response)
def export(owner: Owner, finance: Finance, rows: Selection) -> Response:
    """Отдает выбранные записи в файле CSV."""
    return Response(
        finance.export.export_to_csv(owner, rows),
        media_type="text/csv",
        headers={
            "Content-Disposition": 'attachment; filename="transactions_export.csv"'
        },
    )


@app.delete("/api/v1/transactions/{transaction_id}", status_code=204)
def cancel(
    transaction_id: int, owner: WritingOwner, finance: Finance, rows: Selection
) -> Response:
    """Отменяет только операцию из текущей выборки с восстановлением остатков."""
    if not any(row.id == transaction_id for row in rows):
        raise HTTPException(404, "Операции нет в выбранном журнале.")
    finance.transactions.delete_transaction(transaction_id, owner)
    return Response(status_code=204)


@app.put("/api/v1/budget", status_code=204)
def set_budget(data: BudgetSet, owner: WritingOwner, finance: Finance) -> Response:
    """Устанавливает лимит категории на месяц."""
    finance.budgets.set_budget(
        owner, data.category_id, data.month, data.year, data.limit_amount
    )
    return Response(status_code=204)


@app.get("/api/v1/budget", response_model=BudgetStatus)
def budget_status(
    period: Annotated[BudgetPeriod, Query()], owner: Owner, finance: Finance
) -> BudgetStatus:
    """Возвращает освоение лимита за запрошенный месяц."""
    spent, percent, indicator = finance.budgets.calculate_status(
        owner, period.category_id, period.month, period.year
    )
    return BudgetStatus(spent=spent, percent=percent, indicator=indicator)
