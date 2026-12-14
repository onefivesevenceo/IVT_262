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
