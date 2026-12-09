"""Реестр модулей. Новый модуль = папка с models.py/schemas.py/router.py + строка здесь."""
from app.modules.auth.router import router as auth_router
from app.modules.events.router import router as events_router
from app.modules.expenses.router import router as expenses_router
from app.modules.shopping.router import router as shopping_router
from app.modules.tasks.router import router as tasks_router
from app.modules.users.router import router as users_router
from app.modules.pets.router import router as pets_router
from app.modules.discount_cards.router import router as discount_cards_router
from app.modules.expenses.internal import router as expense_digest_router
from app.modules.utilities.router import router as utilities_router

# импорт моделей нужен, чтобы Base.metadata знала про все таблицы
from app.modules.events import models as _e  # noqa: F401
from app.modules.expenses import models as _x  # noqa: F401
from app.modules.shopping import models as _s  # noqa: F401
from app.modules.tasks import models as _t  # noqa: F401
from app.modules.pets import models as _p  # noqa: F401
from app.modules.discount_cards import models as _dc  # noqa: F401
from app.modules.utilities import models as _u  # noqa: F401

routers = [
    auth_router,
    users_router,
    shopping_router,
    tasks_router,
    expenses_router,
    events_router,
    pets_router,
    discount_cards_router,
    utilities_router,
    expense_digest_router,
]
