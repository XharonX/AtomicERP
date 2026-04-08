"""
stock/api.py
------------
Inventory module API: Product, StockLocation, StockMove CRUD + transitions.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import List, Optional

from django.shortcuts import get_object_or_404
from ninja import Router, Schema
from ninja.errors import HttpError
from ninja.pagination import paginate

from core.exceptions import AtomicERPException
from stock.models import Product, ProductCategory, StockLocation, StockMove, StockValuationLine

router = Router()


# ---------------------------------------------------------------------------
# Schemas — Product
# ---------------------------------------------------------------------------

class ProductCategoryOut(Schema):
    id:   str
    name: str

    @staticmethod
    def from_orm(obj: ProductCategory) -> "ProductCategoryOut":
        return ProductCategoryOut(id=str(obj.id), name=obj.name)


class ProductOut(Schema):
    id:             str
    internal_ref:   str
    name:           str
    category_id:    Optional[str]
    category_name:  Optional[str]
    uom:            str
    sale_price:     Decimal
    purchase_price: Decimal
    reorder_point:  Decimal
    reorder_qty:    Decimal
    is_active:      bool

    @staticmethod
    def from_orm(obj: Product) -> "ProductOut":
        return ProductOut(
            id=str(obj.id),
            internal_ref=obj.internal_ref,
            name=obj.name,
            category_id=str(obj.category_id) if obj.category_id else None,
            category_name=str(obj.category) if obj.category_id else None,
            uom=obj.uom,
            sale_price=obj.sale_price,
            purchase_price=obj.purchase_price,
            reorder_point=obj.reorder_point,
            reorder_qty=obj.reorder_qty,
            is_active=obj.is_active,
        )


class ProductIn(Schema):
    internal_ref:   str
    name:           str
    category_id:    Optional[str] = None
    uom:            str = "unit"
    sale_price:     Decimal = Decimal("0")
    purchase_price: Decimal = Decimal("0")
    reorder_point:  Decimal = Decimal("0")
    reorder_qty:    Decimal = Decimal("0")
    description:    str = ""
    attributes:     dict = {}
    is_active:      bool = True


# ---------------------------------------------------------------------------
# Schemas — StockLocation
# ---------------------------------------------------------------------------

class StockLocationOut(Schema):
    id:            str
    name:          str
    full_name:     str
    location_type: str
    parent_id:     Optional[str]
    is_active:     bool

    @staticmethod
    def from_orm(obj: StockLocation) -> "StockLocationOut":
        return StockLocationOut(
            id=str(obj.id),
            name=obj.name,
            full_name=obj.full_name,
            location_type=obj.location_type,
            parent_id=str(obj.parent_id) if obj.parent_id else None,
            is_active=obj.is_active,
        )


class StockLocationIn(Schema):
    name:          str
    location_type: str = "internal"
    parent_id:     Optional[str] = None
    is_active:     bool = True


# ---------------------------------------------------------------------------
# Schemas — StockMove
# ---------------------------------------------------------------------------

class StockMoveOut(Schema):
    id:            str
    reference:     str
    state:         str
    move_type:     str
    product_id:    str
    product_ref:   str
    location_src_id:  str
    location_src:     str
    location_dest_id: str
    location_dest:    str
    qty_demand:    Decimal
    qty_done:      Decimal
    unit_cost:     Decimal
    origin_ref:    str
    scheduled_date: Optional[date]
    done_at:       Optional[str]
    notes:         str

    @staticmethod
    def from_orm(obj: StockMove) -> "StockMoveOut":
        return StockMoveOut(
            id=str(obj.id),
            reference=obj.reference,
            state=obj.state,
            move_type=obj.move_type,
            product_id=str(obj.product_id),
            product_ref=obj.product.internal_ref,
            location_src_id=str(obj.location_src_id),
            location_src=str(obj.location_src),
            location_dest_id=str(obj.location_dest_id),
            location_dest=str(obj.location_dest),
            qty_demand=obj.qty_demand,
            qty_done=obj.qty_done,
            unit_cost=obj.unit_cost,
            origin_ref=obj.origin_ref,
            scheduled_date=obj.scheduled_date,
            done_at=obj.done_at.isoformat() if obj.done_at else None,
            notes=obj.notes,
        )


class StockMoveIn(Schema):
    reference:      str
    move_type:      str = "internal"
    product_id:     str
    location_src_id:  str
    location_dest_id: str
    qty_demand:     Decimal
    unit_cost:      Decimal = Decimal("0")
    origin_ref:     str = ""
    scheduled_date: Optional[date] = None
    notes:          str = ""


class DoneIn(Schema):
    qty_done: Decimal
    reason:   str = ""


class TransitionIn(Schema):
    reason: str = ""


# ---------------------------------------------------------------------------
# Product endpoints
# ---------------------------------------------------------------------------

@router.get("/categories", response=List[ProductCategoryOut], summary="List product categories")
def list_categories(request):
    return [ProductCategoryOut.from_orm(c) for c in ProductCategory.objects.order_by("name")]


@router.get("/products", response=List[ProductOut], summary="List products")
@paginate
def list_products(request, active_only: bool = True, search: Optional[str] = None):
    qs = Product.objects.select_related("category").order_by("internal_ref")
    if active_only:
        qs = qs.filter(is_active=True)
    if search:
        qs = qs.filter(name__icontains=search) | qs.filter(internal_ref__icontains=search)
    return [ProductOut.from_orm(p) for p in qs]


@router.post("/products", response=ProductOut, summary="Create product")
def create_product(request, payload: ProductIn):
    data = payload.dict()
    category = None
    if cat_id := data.pop("category_id"):
        category = get_object_or_404(ProductCategory, pk=cat_id)
    product = Product.objects.create(
        **data, category=category,
        created_by=request.auth, updated_by=request.auth,
    )
    return ProductOut.from_orm(product)


@router.get("/products/{product_id}", response=ProductOut, summary="Get product")
def get_product(request, product_id: str):
    return ProductOut.from_orm(get_object_or_404(Product.objects.select_related("category"), pk=product_id))


@router.put("/products/{product_id}", response=ProductOut, summary="Update product")
def update_product(request, product_id: str, payload: ProductIn):
    product = get_object_or_404(Product, pk=product_id)
    data = payload.dict()
    if cat_id := data.pop("category_id"):
        product.category = get_object_or_404(ProductCategory, pk=cat_id)
    else:
        product.category = None
    for field, value in data.items():
        setattr(product, field, value)
    product.updated_by = request.auth
    product.save()
    return ProductOut.from_orm(product)


# ---------------------------------------------------------------------------
# Stock Location endpoints
# ---------------------------------------------------------------------------

@router.get("/locations", response=List[StockLocationOut], summary="List stock locations")
def list_locations(request, location_type: Optional[str] = None):
    qs = StockLocation.objects.filter(is_active=True).order_by("full_name")
    if location_type:
        qs = qs.filter(location_type=location_type)
    return [StockLocationOut.from_orm(loc) for loc in qs]


@router.post("/locations", response=StockLocationOut, summary="Create stock location")
def create_location(request, payload: StockLocationIn):
    data = payload.dict()
    parent = None
    if parent_id := data.pop("parent_id"):
        parent = get_object_or_404(StockLocation, pk=parent_id)
    loc = StockLocation.objects.create(
        **data, parent=parent,
        created_by=request.auth, updated_by=request.auth,
    )
    return StockLocationOut.from_orm(loc)


# ---------------------------------------------------------------------------
# Stock Move endpoints
# ---------------------------------------------------------------------------

@router.get("/moves", response=List[StockMoveOut], summary="List stock moves")
@paginate
def list_moves(request, state: Optional[str] = None, product_id: Optional[str] = None):
    qs = StockMove.objects.select_related(
        "product", "location_src", "location_dest"
    ).order_by("-created_at")
    if state:
        qs = qs.filter(state=state)
    if product_id:
        qs = qs.filter(product_id=product_id)
    return [StockMoveOut.from_orm(m) for m in qs]


@router.post("/moves", response=StockMoveOut, summary="Create stock move")
def create_move(request, payload: StockMoveIn):
    data = payload.dict()
    product     = get_object_or_404(Product, pk=data.pop("product_id"))
    location_src  = get_object_or_404(StockLocation, pk=data.pop("location_src_id"))
    location_dest = get_object_or_404(StockLocation, pk=data.pop("location_dest_id"))
    move = StockMove.objects.create(
        **data,
        product=product,
        location_src=location_src,
        location_dest=location_dest,
        created_by=request.auth,
        updated_by=request.auth,
    )
    return StockMoveOut.from_orm(move)


@router.get("/moves/{move_id}", response=StockMoveOut, summary="Get stock move")
def get_move(request, move_id: str):
    move = get_object_or_404(
        StockMove.objects.select_related("product", "location_src", "location_dest"),
        pk=move_id,
    )
    return StockMoveOut.from_orm(move)


# ---------------------------------------------------------------------------
# Stock Move transitions
# ---------------------------------------------------------------------------

def _transition(request, move_id: str, target: str, reason: str):
    move = get_object_or_404(StockMove, pk=move_id)
    try:
        move.transition(target, request.auth, reason=reason)
    except AtomicERPException as exc:
        raise HttpError(400, str(exc))
    move.refresh_from_db()
    return StockMoveOut.from_orm(move)


@router.post("/moves/{move_id}/confirm", response=StockMoveOut, summary="Confirm move (reserve stock)")
def confirm_move(request, move_id: str, payload: TransitionIn):
    return _transition(request, move_id, "confirmed", payload.reason)


@router.post("/moves/{move_id}/done", response=StockMoveOut, summary="Execute move")
def done_move(request, move_id: str, payload: DoneIn):
    move = get_object_or_404(StockMove, pk=move_id)
    move.qty_done = payload.qty_done
    move.updated_by = request.auth
    move.save(update_fields=["qty_done", "updated_by", "updated_at"])
    try:
        move.transition("done", request.auth, reason=payload.reason)
    except AtomicERPException as exc:
        raise HttpError(400, str(exc))
    move.refresh_from_db()
    return StockMoveOut.from_orm(move)


@router.post("/moves/{move_id}/cancel", response=StockMoveOut, summary="Cancel move")
def cancel_move(request, move_id: str, payload: TransitionIn):
    return _transition(request, move_id, "canceled", payload.reason)


# ---------------------------------------------------------------------------
# Inventory report
# ---------------------------------------------------------------------------

class OnHandOut(Schema):
    product_id:   str
    internal_ref: str
    product_name: str
    uom:          str
    qty_on_hand:  Decimal


@router.get("/report/on-hand", response=List[OnHandOut], summary="Current on-hand quantities")
def report_on_hand(request, location_id: Optional[str] = None):
    location = None
    if location_id:
        location = get_object_or_404(StockLocation, pk=location_id)

    products = Product.objects.filter(is_active=True).order_by("internal_ref")
    result = []
    for p in products:
        qty = p.on_hand_qty(location=location)
        result.append(OnHandOut(
            product_id=str(p.id),
            internal_ref=p.internal_ref,
            product_name=p.name,
            uom=p.uom,
            qty_on_hand=qty,
        ))
    return result
