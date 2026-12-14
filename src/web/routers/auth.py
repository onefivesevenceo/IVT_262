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
