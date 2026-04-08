"""
purchase/api.py
---------------
Purchase module API: Vendor CRUD + PurchaseOrder CRUD + workflow transitions.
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
from purchase.models import PurchaseOrder, PurchaseOrderLine, Vendor

router = Router()


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class VendorOut(Schema):
    id:            str
    name:          str
    email:         str
    phone:         str
    tax_id:        str
    payment_terms: int
    is_active:     bool

    @staticmethod
    def from_orm(v: Vendor) -> "VendorOut":
        return VendorOut(
            id=str(v.id), name=v.name, email=v.email,
            phone=v.phone, tax_id=v.tax_id,
            payment_terms=v.payment_terms, is_active=v.is_active,
        )


class VendorIn(Schema):
    name:          str
    email:         str = ""
    phone:         str = ""
    tax_id:        str = ""
    payment_terms: int = 30
    is_active:     bool = True


class POLineOut(Schema):
    id:           str
    sequence:     int
    product_code: str
    product_name: str
    quantity:     Decimal
    qty_received: Decimal
    unit_price:   Decimal
    discount_pct: Decimal
    tax_rate:     Decimal
    line_total:   Decimal
    tax_amount:   Decimal
    is_locked:    bool


class PurchaseOrderOut(Schema):
    id:               str
    reference:        str
    state:            str
    vendor_id:        str
    vendor_name:      str
    order_date:       date
    expected_date:    Optional[date]
    source:           str
    subtotal:         Decimal
    discount:         Decimal
    tax_amount:       Decimal
    grand_total:      Decimal
    notes:            str
    lines:            List[POLineOut] = []

    @staticmethod
    def from_orm(obj: PurchaseOrder) -> "PurchaseOrderOut":
        return PurchaseOrderOut(
            id=str(obj.id),
            reference=obj.reference,
            state=obj.state,
            vendor_id=str(obj.vendor_id),
            vendor_name=str(obj.vendor),
            order_date=obj.order_date,
            expected_date=obj.expected_date,
            source=obj.source,
            subtotal=obj.subtotal,
            discount=obj.discount,
            tax_amount=obj.tax_amount,
            grand_total=obj.grand_total,
            notes=obj.notes,
            lines=[
                POLineOut(
                    id=str(ln.id),
                    sequence=ln.sequence,
                    product_code=ln.product_code,
                    product_name=ln.product_name,
                    quantity=ln.quantity,
                    qty_received=ln.qty_received,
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


class PurchaseOrderIn(Schema):
    reference:        str
    vendor_id:        str
    order_date:       date
    expected_date:    Optional[date] = None
    source:           str = "manual"
    delivery_address: dict = {}
    discount:         Decimal = Decimal("0")
    notes:            str = ""


class POLineIn(Schema):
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
# Vendor endpoints
# ---------------------------------------------------------------------------

@router.get("/vendors", response=List[VendorOut], summary="List vendors")
@paginate
def list_vendors(request, active_only: bool = True):
    qs = Vendor.objects.order_by("name")
    if active_only:
        qs = qs.filter(is_active=True)
    return [VendorOut.from_orm(v) for v in qs]


@router.post("/vendors", response=VendorOut, summary="Create vendor")
def create_vendor(request, payload: VendorIn):
    vendor = Vendor.objects.create(**payload.dict(), created_by=request.auth, updated_by=request.auth)
    return VendorOut.from_orm(vendor)


@router.get("/vendors/{vendor_id}", response=VendorOut, summary="Get vendor")
def get_vendor(request, vendor_id: str):
    return VendorOut.from_orm(get_object_or_404(Vendor, pk=vendor_id))


@router.put("/vendors/{vendor_id}", response=VendorOut, summary="Update vendor")
def update_vendor(request, vendor_id: str, payload: VendorIn):
    vendor = get_object_or_404(Vendor, pk=vendor_id)
    for field, value in payload.dict().items():
        setattr(vendor, field, value)
    vendor.updated_by = request.auth
    vendor.save()
    return VendorOut.from_orm(vendor)


# ---------------------------------------------------------------------------
# Purchase Order endpoints
# ---------------------------------------------------------------------------

@router.get("/orders", response=List[PurchaseOrderOut], summary="List purchase orders")
@paginate
def list_orders(request, state: Optional[str] = None):
    qs = PurchaseOrder.objects.select_related("vendor").prefetch_related("lines").order_by("-created_at")
    if state:
        qs = qs.filter(state=state)
    return [PurchaseOrderOut.from_orm(o) for o in qs]


@router.post("/orders", response=PurchaseOrderOut, summary="Create purchase order")
def create_order(request, payload: PurchaseOrderIn):
    data = payload.dict()
    vendor = get_object_or_404(Vendor, pk=data.pop("vendor_id"))
    order = PurchaseOrder.objects.create(
        **data, vendor=vendor,
        created_by=request.auth, updated_by=request.auth,
    )
    return PurchaseOrderOut.from_orm(order)


@router.get("/orders/{order_id}", response=PurchaseOrderOut, summary="Get purchase order")
def get_order(request, order_id: str):
    order = get_object_or_404(
        PurchaseOrder.objects.select_related("vendor").prefetch_related("lines"),
        pk=order_id,
    )
    return PurchaseOrderOut.from_orm(order)


@router.put("/orders/{order_id}", response=PurchaseOrderOut, summary="Update purchase order")
def update_order(request, order_id: str, payload: PurchaseOrderIn):
    order = get_object_or_404(PurchaseOrder, pk=order_id)
    if order.state not in ("draft", "sent"):
        raise HttpError(400, "Only draft or sent orders can be edited.")
    data = payload.dict()
    vendor = get_object_or_404(Vendor, pk=data.pop("vendor_id"))
    for field, value in data.items():
        setattr(order, field, value)
    order.vendor = vendor
    order.updated_by = request.auth
    order.save()
    return PurchaseOrderOut.from_orm(order)


@router.delete("/orders/{order_id}", response={204: None}, summary="Delete draft order")
def delete_order(request, order_id: str):
    order = get_object_or_404(PurchaseOrder, pk=order_id)
    if order.state != "draft":
        raise HttpError(400, "Only draft orders can be deleted.")
    order.delete()
    return 204, None


# ---------------------------------------------------------------------------
# Line endpoints
# ---------------------------------------------------------------------------

@router.post("/orders/{order_id}/lines", response=PurchaseOrderOut, summary="Add line item")
def add_line(request, order_id: str, payload: POLineIn):
    order = get_object_or_404(PurchaseOrder, pk=order_id)
    if order.state not in ("draft", "sent"):
        raise HttpError(400, "Lines can only be added to draft or sent orders.")
    PurchaseOrderLine.objects.create(
        order=order, created_by=request.auth, updated_by=request.auth, **payload.dict()
    )
    order.refresh_from_db()
    return PurchaseOrderOut.from_orm(order)


@router.delete("/orders/{order_id}/lines/{line_id}", response={204: None}, summary="Remove line item")
def remove_line(request, order_id: str, line_id: str):
    order = get_object_or_404(PurchaseOrder, pk=order_id)
    if order.state not in ("draft", "sent"):
        raise HttpError(400, "Lines can only be removed from draft or sent orders.")
    line = get_object_or_404(PurchaseOrderLine, pk=line_id, order=order)
    line.delete()
    order.recompute_totals()
    return 204, None


# ---------------------------------------------------------------------------
# Workflow transitions
# ---------------------------------------------------------------------------

def _transition(request, order_id: str, target: str, reason: str):
    order = get_object_or_404(PurchaseOrder, pk=order_id)
    try:
        order.transition(target, request.auth, reason=reason)
    except AtomicERPException as exc:
        raise HttpError(400, str(exc))
    order.refresh_from_db()
    return PurchaseOrderOut.from_orm(order)


@router.post("/orders/{order_id}/send",    response=PurchaseOrderOut, summary="Send to vendor")
def send_order(request, order_id: str, payload: TransitionIn):
    return _transition(request, order_id, "sent", payload.reason)


@router.post("/orders/{order_id}/confirm", response=PurchaseOrderOut, summary="Confirm order")
def confirm_order(request, order_id: str, payload: TransitionIn):
    return _transition(request, order_id, "confirmed", payload.reason)


@router.post("/orders/{order_id}/receive", response=PurchaseOrderOut, summary="Mark as received")
def receive_order(request, order_id: str, payload: TransitionIn):
    return _transition(request, order_id, "received", payload.reason)


@router.post("/orders/{order_id}/invoice", response=PurchaseOrderOut, summary="Mark as invoiced")
def invoice_order(request, order_id: str, payload: TransitionIn):
    return _transition(request, order_id, "invoiced", payload.reason)


@router.post("/orders/{order_id}/cancel",  response=PurchaseOrderOut, summary="Cancel order")
def cancel_order(request, order_id: str, payload: TransitionIn):
    return _transition(request, order_id, "canceled", payload.reason)
