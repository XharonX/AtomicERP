"""
purchase/models.py
------------------
Purchase module document models.

Workflow
~~~~~~~~
    draft → sent → confirmed → received → invoiced
          ↘ canceled  ↗ canceled
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.db import models

from core.exceptions import TransitionConditionError
from core.models import AuditLog, BaseAuditModel, BaseWorkflowModel


# ---------------------------------------------------------------------------
# Vendor (lightweight — no Partner model yet)
# ---------------------------------------------------------------------------

class Vendor(BaseAuditModel):
    """
    Minimal vendor/supplier record.
    Will be absorbed into a full Partner model when a CRM module is added.
    """

    name          = models.CharField(max_length=255, db_index=True)
    email         = models.EmailField(blank=True)
    phone         = models.CharField(max_length=30, blank=True)
    tax_id        = models.CharField(max_length=64, blank=True)
    payment_terms = models.PositiveSmallIntegerField(
        default=30,
        help_text="Payment due in N days.",
    )
    is_active = models.BooleanField(default=True)

    class Meta(BaseAuditModel.Meta):
        verbose_name        = "Vendor"
        verbose_name_plural = "Vendors"
        ordering            = ["name"]

    def __str__(self) -> str:
        return self.name


# ---------------------------------------------------------------------------
# Purchase Order
# ---------------------------------------------------------------------------

class PurchaseOrder(BaseWorkflowModel):
    """
    Top-level purchasing document.

    States
    ------
    draft       Editable. RFQ stage.
    sent        PO sent to vendor. Lines still adjustable.
    confirmed   Vendor acknowledged. Lines locked.
    received    Goods received (partial receipts tracked via StockMove).
    invoiced    Vendor invoice matched and posted.
    canceled    Terminal.
    """

    INITIAL_STATE = "draft"

    WORKFLOW_TRANSITIONS: dict[str, list[str]] = {
        "draft":     ["sent",      "canceled"],
        "sent":      ["confirmed", "canceled"],
        "confirmed": ["received",  "canceled"],
        "received":  ["invoiced"],
        "invoiced":  [],
        "canceled":  [],
    }

    class POSource(models.TextChoices):
        MANUAL    = "manual",    "Manual Entry"
        REORDER   = "reorder",   "Auto Reorder"
        SALE_LINK = "sale_link", "Linked from Sale"

    # ------------------------------------------------------------------
    # Columns
    # ------------------------------------------------------------------

    reference = models.CharField(max_length=64, unique=True, db_index=True)

    vendor = models.ForeignKey(
        Vendor,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
    )

    order_date    = models.DateField()
    expected_date = models.DateField(null=True, blank=True)

    source = models.CharField(
        max_length=20,
        choices=POSource.choices,
        default=POSource.MANUAL,
    )

    delivery_address = models.JSONField(default=dict, blank=True)

    subtotal    = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    discount    = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_amount  = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta(BaseWorkflowModel.Meta):
        verbose_name        = "Purchase Order"
        verbose_name_plural = "Purchase Orders"
        ordering            = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.reference} — {self.vendor} [{self.state}]"

    # ------------------------------------------------------------------
    # Amount helpers
    # ------------------------------------------------------------------

    def recompute_totals(self) -> None:
        agg = self.lines.aggregate(
            sub=models.Sum("line_total"),
            tax=models.Sum("tax_amount"),
        )
        self.subtotal    = agg["sub"] or 0
        self.tax_amount  = agg["tax"] or 0
        self.grand_total = self.subtotal - self.discount + self.tax_amount
        self.save(update_fields=["subtotal", "discount", "tax_amount", "grand_total"])

    # ------------------------------------------------------------------
    # Workflow hooks
    # ------------------------------------------------------------------

    def _pre_transition(self, from_state: str, to_state: str, user, **kwargs) -> None:
        if to_state in ("sent", "confirmed"):
            if not self.lines.exists():
                raise TransitionConditionError(
                    f"Cannot move to '{to_state}' with no line items.",
                    current_state=from_state,
                    target_state=to_state,
                )
            if self.grand_total <= 0:
                raise TransitionConditionError(
                    "Grand total must be greater than zero.",
                    current_state=from_state,
                    target_state=to_state,
                )

    def _post_transition(self, from_state: str, to_state: str, user, **kwargs) -> None:
        if to_state == "confirmed":
            self.lines.update(is_locked=True)
            AuditLog.log_change(
                instance=self,
                actor=user,
                action=AuditLog.Action.UPDATE,
                detail="Line items locked on confirmation.",
            )
        elif to_state == "received":
            pass  # TODO: StockMove.create_for_purchase_order(self, user)
        elif to_state == "invoiced":
            pass  # TODO: AccountMove.create_vendor_bill(self, user)
        elif to_state == "canceled":
            pass  # TODO: StockMove.release_reservation(self, user)


# ---------------------------------------------------------------------------
# Purchase Order Line
# ---------------------------------------------------------------------------

class PurchaseOrderLine(BaseAuditModel):
    """Single line on a PurchaseOrder."""

    order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="lines",
    )

    product_code = models.CharField(max_length=64, db_index=True)
    product_name = models.CharField(max_length=255)

    quantity     = models.DecimalField(max_digits=12, decimal_places=4)
    qty_received = models.DecimalField(
        max_digits=12, decimal_places=4, default=0,
        help_text="Cumulative quantity received via StockMove receipts.",
    )
    unit_price   = models.DecimalField(max_digits=18, decimal_places=2)
    discount_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    tax_rate     = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    line_total   = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_amount   = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    is_locked = models.BooleanField(default=False, db_index=True)
    sequence  = models.PositiveSmallIntegerField(default=0)

    class Meta(BaseAuditModel.Meta):
        verbose_name        = "Purchase Order Line"
        verbose_name_plural = "Purchase Order Lines"
        ordering            = ["order", "sequence"]

    def __str__(self) -> str:
        return f"{self.order.reference} / {self.product_code} × {self.quantity}"

    @property
    def qty_pending(self) -> Decimal:
        return Decimal(str(self.quantity)) - Decimal(str(self.qty_received))

    def compute_amounts(self) -> None:
        cent       = Decimal("0.01")
        gross      = Decimal(str(self.quantity)) * Decimal(str(self.unit_price))
        discounted = gross * (1 - Decimal(str(self.discount_pct)) / 100)
        self.line_total = discounted.quantize(cent, rounding=ROUND_HALF_UP)
        self.tax_amount = (
            discounted * Decimal(str(self.tax_rate)) / 100
        ).quantize(cent, rounding=ROUND_HALF_UP)

    def save(self, *args, **kwargs):
        self.compute_amounts()
        super().save(*args, **kwargs)
        self.order.recompute_totals()
