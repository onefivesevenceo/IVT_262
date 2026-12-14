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
