"""
sale/admin.py
-------------
Django admin registrations for the Sales module.
"""

from django.contrib import admin
from django.utils.html import format_html

from sale.models import SaleOrder, SaleOrderLine


class SaleOrderLineInline(admin.TabularInline):
    model       = SaleOrderLine
    extra       = 0
    readonly_fields = ["line_total", "tax_amount", "is_locked", "created_at"]
    fields      = [
        "sequence", "product_code", "product_name",
        "quantity", "unit_price", "discount_pct", "tax_rate",
        "line_total", "tax_amount", "is_locked",
    ]

    def has_change_permission(self, request, obj=None):
        # Prevent editing locked lines from admin.
        if obj and obj.state != "draft":
            return False
        return super().has_change_permission(request, obj)


@admin.register(SaleOrder)
class SaleOrderAdmin(admin.ModelAdmin):
    list_display   = [
        "reference", "customer_name", "order_date",
        "colored_state", "grand_total", "source", "created_by",
    ]
    list_filter    = ["state", "source", "order_date"]
    search_fields  = ["reference", "customer_name", "customer_email"]
    readonly_fields = [
        "id", "state", "subtotal", "tax_amount", "grand_total",
        "created_at", "updated_at", "created_by", "updated_by",
    ]
    inlines        = [SaleOrderLineInline]
    ordering       = ["-created_at"]

    fieldsets = (
        ("Reference", {"fields": ("id", "reference", "state")}),
        ("Customer",  {"fields": ("customer_name", "customer_email", "customer_phone")}),
        ("Dates",     {"fields": ("order_date", "delivery_date")}),
        ("Source",    {"fields": ("source", "shipping_address")}),
        ("Amounts",   {"fields": ("subtotal", "discount", "tax_amount", "grand_total")}),
        ("Audit",     {"fields": ("created_at", "updated_at", "created_by", "updated_by"),
                       "classes": ("collapse",)}),
        ("Metadata",  {"fields": ("metadata", "notes"), "classes": ("collapse",)}),
    )

    @admin.display(description="State")
    def colored_state(self, obj: SaleOrder) -> str:
        colors = {
            "draft":     "#6c757d",
            "confirmed": "#0d6efd",
            "shipped":   "#fd7e14",
            "invoiced":  "#198754",
            "canceled":  "#dc3545",
        }
        color = colors.get(obj.state, "#000")
        return format_html(
            '<span style="color:{};font-weight:bold;">{}</span>',
            color,
            obj.state.capitalize(),
        )
