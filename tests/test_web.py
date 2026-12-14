from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.web.app import app, get_session


def test_private_dashboard(session: Session) -> None:
    """Проверяет вход, запись расхода, изоляцию двух кабинетов и выход."""

    def database() -> Session:
        """Подставляет изолированную тестовую сессию."""
        return session

    app.dependency_overrides[get_session] = database
    try:
        with TestClient(app) as first, TestClient(app) as second:
            for client, name in [(first, "one"), (second, "two")]:
                data = {"email": f"{name}@example.com", "password": "valid-password"}
                assert (
                    client.post(
                        "/api/v1/register", json={**data, "username": name}
                    ).status_code
                    == 201
                )
                assert client.post("/api/v1/login", json=data).status_code == 200
            account = first.post(
                "/api/v1/accounts", json={"name": "Карта", "initial_balance": "1000"}
            ).json()
            summary = first.get("/api/v1/dashboard").json()
            operation = {
                "account_id": account["id"],
                "category_id": summary["categories"][0]["id"],
                "tx_type": "EXPENSE",
                "amount": "150",
            }
            assert (
                first.post("/api/v1/transactions/", json=operation).status_code == 201
            )
            assert (
                second.post("/api/v1/transactions/", json=operation).status_code == 403
            )
            assert second.get("/api/v1/dashboard").json()["accounts"] == []
            assert "850.00" in first.get("/").text
            assert first.post("/api/v1/logout").status_code == 204
            assert first.get("/api/v1/dashboard").status_code == 401
            assert (
                first.post(
                    "/api/v1/login",
                    json={"email": "one@example.com", "password": "valid-password"},
                ).status_code
                == 200
            )
            assert "850.00" in first.get("/").text
            demo = second.post("/api/v1/demo")
            assert demo.status_code == 200
            assert "Max-Age=2592000" in demo.headers["set-cookie"]
            assert second.get("/api/v1/dashboard").json()["total"] == "24550.00"
            assert "850.00" in first.get("/").text
    finally:
        app.dependency_overrides.pop(get_session)


def test_web_financial_commands(session: Session) -> None:
    """Сверяет перевод, бюджет, выборку, CSV, отмену и архив с остатками."""

    def database() -> Session:
        """Использует тестовую транзакцию."""
        return session

    app.dependency_overrides[get_session] = database
    try:
        with TestClient(app) as client:
            client.post("/api/v1/demo").raise_for_status()
            dashboard = client.get("/api/v1/dashboard").json()
            source = dashboard["accounts"][0]["id"]
            expense = dashboard["history"][0]
            target = client.post(
                "/api/v1/accounts", json={"name": "Резерв", "account_type": "SAVINGS"}
            ).json()["id"]
            moved = client.post(
                "/api/v1/transfers",
                json={
                    "from_account_id": source,
                    "to_account_id": target,
                    "amount": "500",
                },
            ).json()
            query = {"account_id": target, "tx_type": "TRANSFER"}
            filtered = client.get("/api/v1/transactions/", params=query).json()
            assert [row["id"] for row in filtered] == [moved["id"]]
            assert filtered[0]["amount"] == "500.00"
            export = client.get("/api/v1/transactions/export", params=query)
            assert (
                export.content.startswith(b"\xef\xbb\xbf")
                and len(export.text.splitlines()) == 2
            )
            period = {
                "category_id": expense["category_id"],
                "year": int(expense["timestamp"][:4]),
                "month": int(expense["timestamp"][5:7]),
            }
            assert (
                client.put(
                    "/api/v1/budget", json={**period, "limit_amount": "500"}
                ).status_code
                == 204
            )
            status = client.get("/api/v1/budget", params=period).json()
            assert status["spent"] == "450.00" and status["indicator"].startswith(
                "YELLOW"
            )
            assert (
                client.delete(
                    f"/api/v1/transactions/{expense['id']}", params=query
                ).status_code
                == 404
            )
            assert (
                client.delete(
                    f"/api/v1/transactions/{moved['id']}", params=query
                ).status_code
                == 204
            )
            assert [
                a["balance"] for a in client.get("/api/v1/dashboard").json()["accounts"]
            ] == ["24550.00", "0.00"]
            assert client.post(f"/api/v1/accounts/{target}/archive").status_code == 204
            assert len(client.get("/api/v1/dashboard").json()["accounts"]) == 1
            assert "Скачать показанные операции" in client.get("/").text
    finally:
        app.dependency_overrides.pop(get_session)


def test_account_and_category_choices(session: Session) -> None:
    """Сверяет выбор счёта, группировку категорий и состав бюджета."""

    def database() -> Session:
        """Подключает тестовую транзакцию."""
        return session

    app.dependency_overrides[get_session] = database
    try:
        with TestClient(app) as client:
            client.post("/api/v1/demo").raise_for_status()
            dashboard = client.get("/api/v1/dashboard").json()
            account_id = dashboard["accounts"][0]["id"]
            page = client.get("/").text
            assert f'type="hidden" name="account_id" value="{account_id}"' in page
            assert '<select name="account_id">' not in page
            assert page.count('<optgroup label="Расходы">') == 2
            assert page.count('<optgroup label="Доходы">') == 2
            budget = page.split('id="budget-form"', 1)[1].split("</select>", 1)[0]
            assert budget.count("<option") == 14
            assert "Транспорт" in budget and "Стипендия" not in budget
            assert len(dashboard["categories"]) == 20
            client.post("/api/v1/accounts", json={"name": "Резерв"}).raise_for_status()
            page = client.get("/").text
            choices = page.split('<select name="account_id">', 1)[1].split(
                "</select>", 1
            )[0]
            assert "Резерв" in choices and "На каждый день" in choices
            assert "24550.00 ₽" in choices
    finally:
        del app.dependency_overrides[get_session]
