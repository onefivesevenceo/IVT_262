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
