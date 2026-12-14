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
