"""
AtomicERP/api.py
----------------
Root NinjaAPI instance.  All per-app routers are mounted here.

URL: /api/v1/...
Docs: /api/v1/docs   (Swagger UI)
"""

from ninja import NinjaAPI
from ninja.security import django_auth

api = NinjaAPI(
    title="Atomic ERP API",
    version="1.0.0",
    description="Modular ERP — Sales, Purchase, Inventory",
    auth=django_auth,
    urls_namespace="api",
)

# Per-app routers — imported here to keep urls.py clean.
from core.api import router as core_router          # noqa: E402
from sale.api import router as sale_router          # noqa: E402
from purchase.api import router as purchase_router  # noqa: E402
from stock.api import router as stock_router        # noqa: E402

api.add_router("/auth",     core_router,     tags=["Auth"])
api.add_router("/sales",    sale_router,     tags=["Sales"])
api.add_router("/purchase", purchase_router, tags=["Purchase"])
api.add_router("/stock",    stock_router,    tags=["Stock"])
