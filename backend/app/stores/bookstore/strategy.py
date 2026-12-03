from typing import List
from app.stores._base.strategy_base import BaseStoreTypeStrategy, FieldConfig


class BookstoreStoreStrategy(BaseStoreTypeStrategy):
    code: str = "bookstore"
    name: str = "Bookstore"
    description: str = "Books, academic textbooks, novels, stationery, notebooks, and publishing goods."
    default_units: List[str] = ["piece", "set", "pack", "box"]
    fields: List[FieldConfig] = [
        FieldConfig(
            field_name="book_category",
            field_label="Book / Item Type",
            field_type="select",
            is_required=False,
            options=[
                "Fiction",
                "Non-Fiction",
                "Academic / Textbook",
                "Competitive Exam",
                "Children's Book",
                "Notebook & Diary",
                "Stationery & Art",
                "Magazine / Journal",
            ],
            default_value="Fiction",
            display_order=1,
        ),
        FieldConfig(
            field_name="author",
            field_label="Author / Brand",
            field_type="text",
            is_required=True,
            placeholder="e.g. R.K. Narayan, NCERT, Classmate",
            display_order=2,
        ),
        FieldConfig(
            field_name="publisher",
            field_label="Publisher",
            field_type="text",
            is_required=True,
            placeholder="e.g. Penguin, Oxford, McGraw Hill",
            display_order=3,
        ),
        FieldConfig(
            field_name="isbn",
            field_label="ISBN / Catalog Code",
            field_type="text",
            is_required=False,
            placeholder="e.g. 978-0-14-344229-5",
            display_order=4,
        ),
        FieldConfig(
            field_name="edition",
            field_label="Edition",
            field_type="text",
            is_required=False,
            placeholder="e.g. 2026 Revised Edition",
            display_order=5,
        ),
        FieldConfig(
            field_name="binding",
            field_label="Binding Type",
            field_type="select",
            is_required=False,
            options=["Paperback", "Hardcover", "Spiral Bound", "Board Book", "N/A"],
            default_value="Paperback",
            display_order=6,
        ),
        FieldConfig(
            field_name="language",
            field_label="Language",
            field_type="select",
            is_required=False,
            options=["English", "Hindi", "Gujarati", "Marathi", "Sanskrit", "Bilingual", "Other"],
            default_value="English",
            display_order=7,
        ),
        FieldConfig(
            field_name="publication_year",
            field_label="Publication Year",
            field_type="number",
            is_required=False,
            placeholder="e.g. 2025",
            display_order=8,
        ),
    ]
