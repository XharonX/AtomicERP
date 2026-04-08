"""
stock/admin.py
--------------
Django admin registrations for the Inventory / Stock module.
"""

from django.contrib import admin
from django.utils.html import format_html

from stock.models import (
    Product, ProductCategory,
    StockLocation, StockMove, StockValuationLine,
)


# ---------------------------------------------------------------------------
# Product
# ---------------------------------------------------------------------------

@admin.register(ProductCategory)
class ProductCategoryAdmin(admin.ModelAdmin):
    list_display  = ["name"]
    search_fields = ["name"]
    readonly_fields = ["id", "created_at", "updated_at"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display   = [
        "internal_ref", "name", "category", "uom",
        "sale_price", "purchase_price", "reorder_point", "is_active",
    ]
    list_filter    = ["is_active", "category", "uom"]
    search_fields  = ["internal_ref", "name"]
    readonly_fields = ["id", "created_at", "updated_at"]

    fieldsets = (
        ("Identity",     {"fields": ("id", "internal_ref", "name", "category", "uom", "is_active")}),
        ("Description",  {"fields": ("description", "attributes")}),
        ("Pricing",      {"fields": ("sale_price", "purchase_price")}),
        ("Reorder",      {"fields": ("reorder_point", "reorder_qty")}),
        ("Audit",        {"fields": ("created_at", "updated_at", "created_by", "updated_by"),
                          "classes": ("collapse",)}),
    )


# ---------------------------------------------------------------------------
# Stock Location
# ---------------------------------------------------------------------------

@admin.register(StockLocation)
class StockLocationAdmin(admin.ModelAdmin):
    list_display   = ["full_name", "location_type", "parent", "is_active"]
    list_filter    = ["location_type", "is_active"]
    search_fields  = ["name", "full_name"]
    readonly_fields = ["id", "full_name", "created_at", "updated_at"]


# ---------------------------------------------------------------------------
# Stock Move
# ---------------------------------------------------------------------------

class StockValuationInline(admin.StackedInline):
    model       = StockValuationLine
    extra       = 0
    readonly_fields = ["move", "product", "qty", "unit_cost", "total_cost", "created_at"]
    can_delete  = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(StockMove)
class StockMoveAdmin(admin.ModelAdmin):
    list_display    = [
        "reference", "move_type", "product",
        "location_src", "location_dest",
        "qty_demand", "qty_done", "colored_state", "scheduled_date",
    ]
    list_filter     = ["state", "move_type", "scheduled_date"]
    search_fields   = ["reference", "product__internal_ref", "origin_ref"]
    readonly_fields = [
        "id", "state", "done_at",
        "created_at", "updated_at", "created_by", "updated_by",
    ]
    inlines         = [StockValuationInline]
    ordering        = ["-created_at"]

    fieldsets = (
        ("Reference",  {"fields": ("id", "reference", "state", "move_type", "origin_ref")}),
        ("Product",    {"fields": ("product", "qty_demand", "qty_done", "unit_cost")}),
        ("Locations",  {"fields": ("location_src", "location_dest")}),
        ("Dates",      {"fields": ("scheduled_date", "done_at")}),
        ("Audit",      {"fields": ("created_at", "updated_at", "created_by", "updated_by"),
                        "classes": ("collapse",)}),
        ("Metadata",   {"fields": ("metadata", "notes"), "classes": ("collapse",)}),
    )

    @admin.display(description="State")
    def colored_state(self, obj: StockMove) -> str:
        colors = {
            "draft":     "#6c757d",
            "confirmed": "#0d6efd",
            "done":      "#198754",
            "canceled":  "#dc3545",
        }
        color = colors.get(obj.state, "#000")
        return format_html(
            '<span style="color:{};font-weight:bold;">{}</span>',
            color,
            obj.state.capitalize(),
        )
