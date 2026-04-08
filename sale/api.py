"""
sale/api.py
-----------
Sales module API: SaleOrder CRUD + workflow transitions.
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
from sale.models import SaleOrder, SaleOrderLine

router = Router()


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class SaleOrderLineOut(Schema):
    id:           str
    sequence:     int
    product_code: str
    product_name: str
    quantity:     Decimal
    unit_price:   Decimal
    discount_pct: Decimal
    tax_rate:     Decimal
    line_total:   Decimal
    tax_amount:   Decimal
    is_locked:    bool


class SaleOrderOut(Schema):
    id:            str
    reference:     str
    state:         str
    customer_name: str
    customer_email: str
    customer_phone: str
    order_date:    date
    delivery_date: Optional[date]
    source:        str
    subtotal:      Decimal
    discount:      Decimal
    tax_amount:    Decimal
    grand_total:   Decimal
    notes:         str
    lines:         List[SaleOrderLineOut] = []

    @staticmethod
    def from_orm(obj: SaleOrder) -> "SaleOrderOut":
        return SaleOrderOut(
            id=str(obj.id),
            reference=obj.reference,
            state=obj.state,
            customer_name=obj.customer_name,
            customer_email=obj.customer_email,
            customer_phone=obj.customer_phone,
            order_date=obj.order_date,
            delivery_date=obj.delivery_date,
            source=obj.source,
            subtotal=obj.subtotal,
            discount=obj.discount,
            tax_amount=obj.tax_amount,
            grand_total=obj.grand_total,
            notes=obj.notes,
            lines=[
                SaleOrderLineOut(
                    id=str(ln.id),
                    sequence=ln.sequence,
                    product_code=ln.product_code,
                    product_name=ln.product_name,
                    quantity=ln.quantity,
                    unit_price=ln.unit_price,
                    discount_pct=ln.discount_pct,
                    tax_rate=ln.tax_rate,
                    line_total=ln.line_total,
                    tax_amount=ln.tax_amount,
                    is_locked=ln.is_locked,
                )
                for ln in obj.lines.order_by("sequence")
            ],
        )


class SaleOrderIn(Schema):
    reference:      str
    customer_name:  str
    customer_email: str = ""
    customer_phone: str = ""
    order_date:     date
    delivery_date:  Optional[date] = None
    source:         str = "manual"
    shipping_address: dict = {}
    discount:       Decimal = Decimal("0")
    notes:          str = ""


class SaleOrderLineIn(Schema):
    product_code: str
    product_name: str
    quantity:     Decimal
    unit_price:   Decimal
    discount_pct: Decimal = Decimal("0")
    tax_rate:     Decimal = Decimal("0")
    sequence:     int = 0


class TransitionIn(Schema):
    reason: str = ""


# ---------------------------------------------------------------------------
# Endpoints — Orders
# ---------------------------------------------------------------------------

@router.get("/orders", response=List[SaleOrderOut], summary="List sale orders")
@paginate
def list_orders(request, state: Optional[str] = None):
    qs = SaleOrder.objects.prefetch_related("lines").order_by("-created_at")
    if state:
        qs = qs.filter(state=state)
    return [SaleOrderOut.from_orm(o) for o in qs]


@router.post("/orders", response=SaleOrderOut, summary="Create sale order")
def create_order(request, payload: SaleOrderIn):
    order = SaleOrder.objects.create(
        **payload.dict(),
        created_by=request.auth,
        updated_by=request.auth,
    )
    return SaleOrderOut.from_orm(order)


@router.get("/orders/{order_id}", response=SaleOrderOut, summary="Get sale order")
def get_order(request, order_id: str):
    order = get_object_or_404(SaleOrder.objects.prefetch_related("lines"), pk=order_id)
    return SaleOrderOut.from_orm(order)


@router.put("/orders/{order_id}", response=SaleOrderOut, summary="Update sale order")
def update_order(request, order_id: str, payload: SaleOrderIn):
    order = get_object_or_404(SaleOrder, pk=order_id)
    if order.state != "draft":
        raise HttpError(400, "Only draft orders can be edited.")
    for field, value in payload.dict().items():
        setattr(order, field, value)
    order.updated_by = request.auth
    order.save()
    return SaleOrderOut.from_orm(order)


@router.delete("/orders/{order_id}", response={204: None}, summary="Delete draft order")
def delete_order(request, order_id: str):
    order = get_object_or_404(SaleOrder, pk=order_id)
    if order.state != "draft":
        raise HttpError(400, "Only draft orders can be deleted.")
    order.delete()
    return 204, None


# ---------------------------------------------------------------------------
# Endpoints — Lines
# ---------------------------------------------------------------------------

@router.post("/orders/{order_id}/lines", response=SaleOrderOut, summary="Add line item")
def add_line(request, order_id: str, payload: SaleOrderLineIn):
    order = get_object_or_404(SaleOrder, pk=order_id)
    if order.state != "draft":
        raise HttpError(400, "Lines can only be added to draft orders.")
    SaleOrderLine.objects.create(
        order=order,
        created_by=request.auth,
        updated_by=request.auth,
        **payload.dict(),
    )
    order.refresh_from_db()
    return SaleOrderOut.from_orm(order)


@router.delete(
    "/orders/{order_id}/lines/{line_id}",
    response={204: None},
    summary="Remove line item",
)
def remove_line(request, order_id: str, line_id: str):
    order = get_object_or_404(SaleOrder, pk=order_id)
    if order.state != "draft":
        raise HttpError(400, "Lines can only be removed from draft orders.")
    line = get_object_or_404(SaleOrderLine, pk=line_id, order=order)
    line.delete()
    order.recompute_totals()
    return 204, None


# ---------------------------------------------------------------------------
# Endpoints — Workflow transitions
# ---------------------------------------------------------------------------

def _transition(request, order_id: str, target: str, reason: str):
    order = get_object_or_404(SaleOrder, pk=order_id)
    try:
        order.transition(target, request.auth, reason=reason)
    except AtomicERPException as exc:
        raise HttpError(400, str(exc))
    order.refresh_from_db()
    return SaleOrderOut.from_orm(order)


@router.post("/orders/{order_id}/confirm", response=SaleOrderOut, summary="Confirm order")
def confirm_order(request, order_id: str, payload: TransitionIn):
    return _transition(request, order_id, "confirmed", payload.reason)


@router.post("/orders/{order_id}/ship", response=SaleOrderOut, summary="Mark as shipped")
def ship_order(request, order_id: str, payload: TransitionIn):
    return _transition(request, order_id, "shipped", payload.reason)


@router.post("/orders/{order_id}/invoice", response=SaleOrderOut, summary="Mark as invoiced")
def invoice_order(request, order_id: str, payload: TransitionIn):
    return _transition(request, order_id, "invoiced", payload.reason)


@router.post("/orders/{order_id}/cancel", response=SaleOrderOut, summary="Cancel order")
def cancel_order(request, order_id: str, payload: TransitionIn):
    return _transition(request, order_id, "canceled", payload.reason)
