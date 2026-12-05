from typing import List
from app.stores._base.strategy_base import BaseStoreTypeStrategy, FieldConfig


class GroceryStoreStrategy(BaseStoreTypeStrategy):
    code = "grocery"
    name = "Grocery Store"
    icon = "shopping-basket"
    description = "Daily essentials, packaged food items, groceries, and staples."
    default_units = ["kg", "g", "liter", "ml", "packet", "piece", "box", "dozen"]
    has_expiry_tracking = True
    has_batch_tracking = True
    has_variant_attributes = False

    def get_form_fields(self) -> List[FieldConfig]:
        return [
            FieldConfig(
                field_name="brand",
                field_label="Brand",
                field_type="text",
                is_required=False,
                placeholder="e.g. Nestle, Tata, Amul",
                display_order=1,
            ),
            FieldConfig(
                field_name="weight",
                field_label="Weight / Volume",
                field_type="number",
                is_required=False,
                placeholder="e.g. 500, 1",
                display_order=2,
            ),
            FieldConfig(
                field_name="unit",
                field_label="Unit",
                field_type="select",
                is_required=True,
                options=["kg", "g", "liter", "ml", "packet", "piece", "box", "dozen"],
                default_value="kg",
                display_order=3,
            ),
            FieldConfig(
                field_name="mrp",
                field_label="MRP",
                field_type="number",
                is_required=False,
                placeholder="Maximum Retail Price",
                display_order=4,
            ),
            FieldConfig(
                field_name="expiry_date",
                field_label="Expiry Date",
                field_type="date",
                is_required=False,
                placeholder="YYYY-MM-DD",
                display_order=5,
            ),
            FieldConfig(
                field_name="fssai_license",
                field_label="FSSAI License No.",
                field_type="text",
                is_required=False,
                placeholder="Optional FSSAI number",
                display_order=6,
            ),
        ]

    def get_invoice_display_columns(self) -> List[str]:
        return ["item_name", "qty", "unit", "rate", "discount", "gst", "total"]

    def get_report_sections(self) -> List[str]:
        return [
            "sales_summary",
            "expiry_alerts",
            "low_stock_alerts",
            "gst_breakdown",
            "khata_receivables",
        ]
