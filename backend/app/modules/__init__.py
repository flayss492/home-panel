"""Реестр модулей. Новый модуль = папка с models.py/schemas.py/router.py + строка здесь."""
from app.modules.events.router import router as events_router
from app.modules.expenses.router import router as expenses_router
from app.modules.shopping.router import router as shopping_router
from app.modules.tasks.router import router as tasks_router

# импорт моделей нужен, чтобы Base.metadata знала про все таблицы
from app.modules.events import models as _e  # noqa: F401
from app.modules.expenses import models as _x  # noqa: F401
from app.modules.shopping import models as _s  # noqa: F401
from app.modules.tasks import models as _t  # noqa: F401

routers = [shopping_router, tasks_router, expenses_router, events_router]
