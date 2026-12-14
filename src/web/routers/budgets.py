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
