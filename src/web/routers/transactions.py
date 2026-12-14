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
