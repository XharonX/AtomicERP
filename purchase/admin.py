"""
purchase/admin.py
-----------------
Django admin registrations for the Purchase module.
"""

from django.contrib import admin
from django.utils.html import format_html

from purchase.models import PurchaseOrder, PurchaseOrderLine, Vendor


# ---------------------------------------------------------------------------
# Vendor
# ---------------------------------------------------------------------------

@admin.register(Vendor)
class VendorAdmin(admin.ModelAdmin):
    list_display   = ["name", "email", "phone", "payment_terms", "is_active"]
    list_filter    = ["is_active"]
    search_fields  = ["name", "email", "tax_id"]
    readonly_fields = ["id", "created_at", "updated_at"]


# ---------------------------------------------------------------------------
# Purchase Order
# ---------------------------------------------------------------------------

class PurchaseOrderLineInline(admin.TabularInline):
    model       = PurchaseOrderLine
    extra       = 0
    readonly_fields = ["line_total", "tax_amount", "qty_received", "is_locked", "created_at"]
    fields      = [
        "sequence", "product_code", "product_name",
        "quantity", "qty_received", "unit_price",
        "discount_pct", "tax_rate",
        "line_total", "tax_amount", "is_locked",
    ]

    def has_change_permission(self, request, obj=None):
        if obj and obj.state not in ("draft", "sent"):
            return False
        return super().has_change_permission(request, obj)


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display    = [
        "reference", "vendor", "order_date",
        "colored_state", "grand_total", "source", "created_by",
    ]
    list_filter     = ["state", "source", "order_date"]
    search_fields   = ["reference", "vendor__name"]
    readonly_fields = [
        "id", "state", "subtotal", "tax_amount", "grand_total",
        "created_at", "updated_at", "created_by", "updated_by",
    ]
    inlines         = [PurchaseOrderLineInline]
    ordering        = ["-created_at"]

    fieldsets = (
        ("Reference",  {"fields": ("id", "reference", "state")}),
        ("Vendor",     {"fields": ("vendor",)}),
        ("Dates",      {"fields": ("order_date", "expected_date")}),
        ("Source",     {"fields": ("source", "delivery_address")}),
        ("Amounts",    {"fields": ("subtotal", "discount", "tax_amount", "grand_total")}),
        ("Audit",      {"fields": ("created_at", "updated_at", "created_by", "updated_by"),
                        "classes": ("collapse",)}),
        ("Metadata",   {"fields": ("metadata", "notes"), "classes": ("collapse",)}),
    )

    @admin.display(description="State")
    def colored_state(self, obj: PurchaseOrder) -> str:
        colors = {
            "draft":     "#6c757d",
            "sent":      "#0dcaf0",
            "confirmed": "#0d6efd",
            "received":  "#fd7e14",
            "invoiced":  "#198754",
            "canceled":  "#dc3545",
        }
        color = colors.get(obj.state, "#000")
        return format_html(
            '<span style="color:{};font-weight:bold;">{}</span>',
            color,
            obj.state.capitalize(),
        )
