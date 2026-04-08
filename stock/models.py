"""
stock/models.py
---------------
Inventory / stock module models.

Three concerns
~~~~~~~~~~~~~~
1. Product        — the item catalogue (what we buy/sell).
2. StockLocation  — a named physical or virtual bin (warehouse, shelf, virtual).
3. StockMove      — a double-entry quantity movement between two locations,
                    following its own workflow.

Double-entry principle
~~~~~~~~~~~~~~~~~~~~~~
Every quantity change is a move FROM one location TO another.
"Receiving" goods → move from Suppliers (virtual) → Warehouse.
"Shipping" goods  → move from Warehouse → Customers (virtual).
This ensures stock is always conserved and auditable.

StockMove workflow
~~~~~~~~~~~~~~~~~~
    draft → confirmed → done
          ↘ canceled
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import models, transaction

from core.exceptions import InsufficientStockError, TransitionConditionError
from core.models import AuditLog, BaseAuditModel, BaseWorkflowModel


# ---------------------------------------------------------------------------
# Product
# ---------------------------------------------------------------------------

class ProductCategory(BaseAuditModel):
    """Simple tree-less category for the product catalogue."""

    name        = models.CharField(max_length=128, unique=True)
    description = models.TextField(blank=True)

    class Meta(BaseAuditModel.Meta):
        verbose_name        = "Product Category"
        verbose_name_plural = "Product Categories"
        ordering            = ["name"]

    def __str__(self) -> str:
        return self.name


class Product(BaseAuditModel):
    """
    Master product / item catalogue entry.

    Design notes
    ------------
    * ``internal_ref`` is the SKU-like code used on sale/purchase lines.
      Sale/PurchaseOrderLine.product_code references this value (not a FK yet).
    * Pricing is stored here as a default; actual transaction prices live
      on the order line.
    * ``attributes`` JSONField holds arbitrary variant data (color, size, …)
      without schema migrations.
    """

    class UoM(models.TextChoices):
        UNIT  = "unit",  "Unit"
        KG    = "kg",    "Kilogram"
        G     = "g",     "Gram"
        L     = "l",     "Litre"
        ML    = "ml",    "Millilitre"
        M     = "m",     "Metre"
        BOX   = "box",   "Box"
        DOZEN = "dozen", "Dozen"

    internal_ref   = models.CharField(max_length=64, unique=True, db_index=True)
    name           = models.CharField(max_length=255, db_index=True)
    category       = models.ForeignKey(
        ProductCategory,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="products",
    )
    description    = models.TextField(blank=True)
    uom            = models.CharField(max_length=10, choices=UoM.choices, default=UoM.UNIT)

    sale_price     = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    purchase_price = models.DecimalField(max_digits=18, decimal_places=2, default=0)

    # Reorder policy
    reorder_point  = models.DecimalField(
        max_digits=12, decimal_places=4, default=0,
        help_text="Trigger auto-reorder when on-hand qty falls below this.",
    )
    reorder_qty    = models.DecimalField(
        max_digits=12, decimal_places=4, default=0,
        help_text="Quantity to order when reorder is triggered.",
    )

    is_active      = models.BooleanField(default=True)
    attributes     = models.JSONField(default=dict, blank=True)

    class Meta(BaseAuditModel.Meta):
        verbose_name        = "Product"
        verbose_name_plural = "Products"
        ordering            = ["internal_ref"]

    def __str__(self) -> str:
        return f"[{self.internal_ref}] {self.name}"

    def on_hand_qty(self, location=None) -> Decimal:
        """
        Sum of done stock moves into/out-of this product.
        Optionally scoped to a single destination location.
        """
        qs = StockMove.objects.filter(product=self, state="done")
        if location:
            qs = qs.filter(location_dest=location)
        in_qty  = qs.aggregate(s=models.Sum("qty_done"))["s"] or Decimal(0)
        out_qs  = StockMove.objects.filter(product=self, state="done",
                                           location_src=location) if location else \
                  StockMove.objects.filter(product=self, state="done")
        out_qty = out_qs.aggregate(s=models.Sum("qty_done"))["s"] or Decimal(0)
        # For a destination-only query, return in only.
        if location:
            in_qs   = StockMove.objects.filter(product=self, state="done",
                                               location_dest=location)
            out_qs2 = StockMove.objects.filter(product=self, state="done",
                                               location_src=location)
            return (
                (in_qs.aggregate(s=models.Sum("qty_done"))["s"] or Decimal(0))
                - (out_qs2.aggregate(s=models.Sum("qty_done"))["s"] or Decimal(0))
            )
        return in_qty - out_qty


# ---------------------------------------------------------------------------
# Stock Location
# ---------------------------------------------------------------------------

class StockLocation(BaseAuditModel):
    """
    Named physical or virtual stock location.

    Virtual locations (Suppliers, Customers, Inventory Losses) act as
    source/sink nodes for double-entry stock accounting.
    """

    class LocationType(models.TextChoices):
        INTERNAL = "internal", "Internal (Warehouse / Shelf)"
        SUPPLIER = "supplier", "Supplier (Virtual)"
        CUSTOMER = "customer", "Customer (Virtual)"
        LOSS     = "loss",     "Inventory Loss (Virtual)"
        TRANSIT  = "transit",  "Transit"

    name          = models.CharField(max_length=128)
    full_name     = models.CharField(
        max_length=255, blank=True, db_index=True,
        help_text="Auto-built path, e.g. 'WH/Main/Shelf-A'.",
    )
    parent        = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="children",
    )
    location_type = models.CharField(
        max_length=20,
        choices=LocationType.choices,
        default=LocationType.INTERNAL,
        db_index=True,
    )
    is_active     = models.BooleanField(default=True)

    class Meta(BaseAuditModel.Meta):
        verbose_name        = "Stock Location"
        verbose_name_plural = "Stock Locations"
        ordering            = ["full_name"]

    def __str__(self) -> str:
        return self.full_name or self.name

    def save(self, *args, **kwargs):
        if self.parent:
            self.full_name = f"{self.parent.full_name or self.parent.name}/{self.name}"
        else:
            self.full_name = self.name
        super().save(*args, **kwargs)


# ---------------------------------------------------------------------------
# Stock Move
# ---------------------------------------------------------------------------

class StockMove(BaseWorkflowModel):
    """
    Double-entry quantity movement between two locations.

    Every stock event (receipt, delivery, adjustment) creates one StockMove.
    The move is only committed to stock balances when it reaches 'done'.

    States
    ------
    draft       Planned, not yet reserved.
    confirmed   Quantity reserved in source location.
    done        Movement executed; qty_done debits src, credits dest.
    canceled    Voided. No stock impact.
    """

    INITIAL_STATE = "draft"

    WORKFLOW_TRANSITIONS: dict[str, list[str]] = {
        "draft":     ["confirmed", "canceled"],
        "confirmed": ["done",      "canceled"],
        "done":      [],
        "canceled":  [],
    }

    class MoveType(models.TextChoices):
        RECEIPT     = "receipt",     "Supplier Receipt"
        DELIVERY    = "delivery",    "Customer Delivery"
        INTERNAL    = "internal",    "Internal Transfer"
        ADJUSTMENT  = "adjustment",  "Inventory Adjustment"
        RETURN      = "return",      "Return"

    # ------------------------------------------------------------------
    # Columns
    # ------------------------------------------------------------------

    reference = models.CharField(max_length=64, unique=True, db_index=True)

    move_type = models.CharField(
        max_length=20,
        choices=MoveType.choices,
        default=MoveType.INTERNAL,
        db_index=True,
    )

    product = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="stock_moves",
    )

    location_src  = models.ForeignKey(
        StockLocation,
        on_delete=models.PROTECT,
        related_name="moves_out",
        verbose_name="Source Location",
    )
    location_dest = models.ForeignKey(
        StockLocation,
        on_delete=models.PROTECT,
        related_name="moves_in",
        verbose_name="Destination Location",
    )

    qty_demand  = models.DecimalField(
        max_digits=12, decimal_places=4,
        help_text="Planned quantity.",
    )
    qty_done    = models.DecimalField(
        max_digits=12, decimal_places=4, default=0,
        help_text="Actual quantity moved (set on 'done').",
    )

    scheduled_date = models.DateField(null=True, blank=True)
    done_at        = models.DateTimeField(null=True, blank=True)

    # Optional back-links to source documents (nullable — not all moves
    # originate from a PO or SO).
    origin_ref  = models.CharField(
        max_length=64, blank=True, db_index=True,
        help_text="Reference of the originating document (SO/PO ref).",
    )

    unit_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=0,
        help_text="Cost per unit at time of move (for valuation).",
    )

    class Meta(BaseWorkflowModel.Meta):
        verbose_name        = "Stock Move"
        verbose_name_plural = "Stock Moves"
        ordering            = ["-created_at"]

    def __str__(self) -> str:
        return (
            f"{self.reference} | {self.product.internal_ref} "
            f"{self.qty_demand} {self.product.uom} "
            f"[{self.location_src} → {self.location_dest}] [{self.state}]"
        )

    # ------------------------------------------------------------------
    # Workflow hooks
    # ------------------------------------------------------------------

    def _pre_transition(self, from_state: str, to_state: str, user, **kwargs) -> None:
        if to_state == "confirmed":
            if self.qty_demand <= 0:
                raise TransitionConditionError(
                    "Demand quantity must be greater than zero.",
                    current_state=from_state,
                    target_state=to_state,
                )
            if self.location_src_id == self.location_dest_id:
                raise TransitionConditionError(
                    "Source and destination locations must differ.",
                    current_state=from_state,
                    target_state=to_state,
                )

        if to_state == "done":
            if self.qty_done <= 0:
                raise TransitionConditionError(
                    "Set qty_done before marking the move as done.",
                    current_state=from_state,
                    target_state=to_state,
                )
            # Enforce non-negative stock for INTERNAL / DELIVERY moves only.
            if self.location_src.location_type == StockLocation.LocationType.INTERNAL:
                available = self._available_at_source()
                if available < self.qty_done:
                    raise InsufficientStockError(
                        f"Insufficient stock at {self.location_src}: "
                        f"available={available}, requested={self.qty_done}."
                    )

    def _post_transition(self, from_state: str, to_state: str, user, **kwargs) -> None:
        from django.utils import timezone
        if to_state == "done":
            self.done_at = timezone.now()
            self.save(update_fields=["done_at"])

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _available_at_source(self) -> Decimal:
        """
        Current on-hand quantity at location_src for this product,
        excluding any draft/confirmed moves already committed.
        """
        in_qs  = StockMove.objects.filter(
            product=self.product,
            location_dest=self.location_src,
            state="done",
        )
        out_qs = StockMove.objects.filter(
            product=self.product,
            location_src=self.location_src,
            state="done",
        ).exclude(pk=self.pk)

        in_qty  = in_qs.aggregate(s=models.Sum("qty_done"))["s"] or Decimal(0)
        out_qty = out_qs.aggregate(s=models.Sum("qty_done"))["s"] or Decimal(0)
        return in_qty - out_qty


# ---------------------------------------------------------------------------
# Stock Valuation (simple FIFO layer)
# ---------------------------------------------------------------------------

class StockValuationLine(BaseAuditModel):
    """
    Append-only cost layer written on each 'done' StockMove receipt.

    Supports FIFO cost flow for inventory valuation reports.
    Not used for accounting entries (that belongs to a future accounting module).
    """

    move      = models.OneToOneField(
        StockMove,
        on_delete=models.CASCADE,
        related_name="valuation",
    )
    product   = models.ForeignKey(
        Product,
        on_delete=models.PROTECT,
        related_name="valuation_lines",
    )
    qty       = models.DecimalField(max_digits=12, decimal_places=4)
    unit_cost = models.DecimalField(max_digits=18, decimal_places=2)
    total_cost = models.DecimalField(max_digits=18, decimal_places=2)

    class Meta(BaseAuditModel.Meta):
        verbose_name        = "Stock Valuation Line"
        verbose_name_plural = "Stock Valuation Lines"
        ordering            = ["created_at"]

    def __str__(self) -> str:
        return f"{self.product} | qty={self.qty} @ {self.unit_cost}"
