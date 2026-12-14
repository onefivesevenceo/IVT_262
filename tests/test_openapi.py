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
