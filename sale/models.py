"""
sale/models.py
--------------
Sales module document models.

Workflow
~~~~~~~~
    draft → confirmed → shipped → invoiced
          ↘ canceled  ↗ canceled
"""

from __future__ import annotations

from django.db import models

from core.exceptions import TransitionConditionError
from core.models import AuditLog, BaseAuditModel, BaseWorkflowModel


# ---------------------------------------------------------------------------
# Sale Order
# ---------------------------------------------------------------------------

class SaleOrder(BaseWorkflowModel):
    """
    Top-level sales document.

    States
    ------
    draft       Editable. Line items can be added/removed.
    confirmed   Locked. Stock reservation should happen here.
    shipped     Goods dispatched. Triggers stock deduction in _post_transition.
    invoiced    AR entry created.
    canceled    Terminal state. No further transitions.
    """

    INITIAL_STATE = "draft"

    WORKFLOW_TRANSITIONS: dict[str, list[str]] = {
        "draft":     ["confirmed", "canceled"],
        "confirmed": ["shipped",   "canceled"],
        "shipped":   ["invoiced"],
        "invoiced":  [],
        "canceled":  [],
    }

    class OrderSource(models.TextChoices):
        MANUAL = "manual", "Manual Entry"
        ONLINE = "online", "Online Store"
        IMPORT = "import", "Data Import"

    # ------------------------------------------------------------------
    # Columns
    # ------------------------------------------------------------------

    # Human-readable reference, e.g. "SO-2026-00042"
    reference = models.CharField(max_length=64, unique=True, db_index=True)

    customer_name  = models.CharField(max_length=255)
    customer_email = models.EmailField(blank=True)
    customer_phone = models.CharField(max_length=30, blank=True)

    order_date    = models.DateField()
    delivery_date = models.DateField(null=True, blank=True)

    source = models.CharField(
        max_length=20,
        choices=OrderSource.choices,
        default=OrderSource.MANUAL,
    )

    # Shipping address as JSON — avoids Partner FK until that model exists.
    shipping_address = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            '{"street": "...", "city": "...", "state": "...", '
            '"zip": "...", "country": "MM"}'
        ),
    )

    # Denormalised amounts; recomputed on every line save.
    subtotal    = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    discount    = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_amount  = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    grand_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    class Meta(BaseWorkflowModel.Meta):
        verbose_name        = "Sale Order"
        verbose_name_plural = "Sale Orders"
        ordering            = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.reference} — {self.customer_name} [{self.state}]"

    # ------------------------------------------------------------------
    # Amount helpers
    # ------------------------------------------------------------------

    def recompute_totals(self) -> None:
        """Recalculate and persist subtotal / tax / grand_total from lines."""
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
        if to_state == "confirmed":
            if not self.lines.exists():
                raise TransitionConditionError(
                    "Cannot confirm a sale order with no line items.",
                    current_state=from_state,
                    target_state=to_state,
                )
            if self.grand_total <= 0:
                raise TransitionConditionError(
                    "Grand total must be greater than zero before confirming.",
                    current_state=from_state,
                    target_state=to_state,
                )

    def _post_transition(self, from_state: str, to_state: str, user, **kwargs) -> None:
        """Side-effects run inside the same atomic block as the state change."""
        if to_state == "confirmed":
            # Lock lines so prices can't be edited after confirmation.
            self.lines.update(is_locked=True)
            AuditLog.log_change(
                instance=self,
                actor=user,
                action=AuditLog.Action.UPDATE,
                detail="Line items locked on confirmation.",
            )
        elif to_state == "shipped":
            pass  # TODO: StockMove.create_for_sale_order(self, user)
        elif to_state == "invoiced":
            pass  # TODO: AccountMove.create_for_sale_order(self, user)
        elif to_state == "canceled":
            pass  # TODO: StockMove.release_reservation(self, user)


# ---------------------------------------------------------------------------
# Sale Order Line
# ---------------------------------------------------------------------------

class SaleOrderLine(BaseAuditModel):
    """
    Single line item on a SaleOrder.

    Inherits BaseAuditModel (not BaseWorkflowModel) — lines follow the
    parent order lifecycle, not their own.
    """

    order = models.ForeignKey(
        SaleOrder,
        on_delete=models.CASCADE,
        related_name="lines",
    )

    # Will become FK → Product once the stock/product model exists.
    product_code = models.CharField(max_length=64, db_index=True)
    product_name = models.CharField(max_length=255)

    quantity    = models.DecimalField(max_digits=12, decimal_places=4)
    unit_price  = models.DecimalField(max_digits=18, decimal_places=2)

    # Discount percentage per line (0–100).
    discount_pct = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="e.g. 10.00 for 10 %",
    )

    # Tax rate percentage per line (e.g. 5.00 for 5 %).
    tax_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        help_text="e.g. 5.00 for 5 %",
    )

    # Denormalised; recomputed on save.
    line_total = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    tax_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    # Locked after parent order is confirmed.
    is_locked = models.BooleanField(default=False, db_index=True)

    sequence = models.PositiveSmallIntegerField(
        default=0,
        help_text="Display order within the order.",
    )

    class Meta(BaseAuditModel.Meta):
        verbose_name        = "Sale Order Line"
        verbose_name_plural = "Sale Order Lines"
        ordering            = ["order", "sequence"]

    def __str__(self) -> str:
        return f"{self.order.reference} / {self.product_code} × {self.quantity}"

    # ------------------------------------------------------------------
    # Amount computation
    # ------------------------------------------------------------------

    def compute_amounts(self) -> None:
        from decimal import Decimal, ROUND_HALF_UP
        cent = Decimal("0.01")
        gross      = self.quantity * self.unit_price
        discounted = gross * (1 - self.discount_pct / 100)
        self.line_total = discounted.quantize(cent, rounding=ROUND_HALF_UP)
        self.tax_amount = (discounted * self.tax_rate / 100).quantize(
            cent, rounding=ROUND_HALF_UP
        )

    def save(self, *args, **kwargs):
        self.compute_amounts()
        super().save(*args, **kwargs)
        self.order.recompute_totals()
