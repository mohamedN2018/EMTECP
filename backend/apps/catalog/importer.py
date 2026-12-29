"""Bulk product import from CSV / XLSX.

The first row holds the column names (English or Arabic, see ``COLUMNS``). Rows
are matched by SKU: a known SKU is updated, a new one is created. Every row is
validated and written on its own, so one bad row never blocks the others and the
report says exactly which rows failed and why.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from decimal import Decimal, InvalidOperation

from django.db import transaction

from apps.catalog.models import Category, Product, ProductStatus, ProductVariant
from apps.catalog.services import CatalogService
from apps.core.exceptions import DomainError, ValidationError
from apps.core.services import BaseService

MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 1000
# XLSX is a zip: bound the unpacked size too, or a tiny file could eat the RAM.
MAX_UNPACKED_BYTES = 30 * 1024 * 1024
MAX_PRICE = Decimal("9999999999")

COLUMNS = {
    "name": ("name", "الاسم"),
    "name_en": ("name_en", "الاسم بالإنجليزية"),
    "description": ("description", "الوصف"),
    "category": ("category", "القسم"),
    "sku": ("sku", "الكود"),
    "price": ("price", "السعر"),
    "compare_at_price": ("compare_at_price", "السعر قبل الخصم"),
    "stock": ("stock", "الكمية"),
    "status": ("status", "الحالة"),
}
_ALIASES = {alias: key for key, aliases in COLUMNS.items() for alias in aliases}
_REQUIRED = ("name", "sku", "price")
_STATUSES = {
    "": ProductStatus.DRAFT,
    "draft": ProductStatus.DRAFT,
    "مسودة": ProductStatus.DRAFT,
    "published": ProductStatus.PUBLISHED,
    "منشور": ProductStatus.PUBLISHED,
}
_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")


def _fail(message: str, code: str) -> ValidationError:
    return ValidationError(message, code=code, errors={"file": [message]})


class ProductImportService(BaseService):
    def run(self, *, store, file, dry_run: bool) -> dict:
        rows = self._read(file)
        categories = self._categories(store)
        known_skus = set(
            ProductVariant.all_objects.filter(store=store, is_deleted=False).values_list(
                "sku", flat=True
            )
        )
        results, seen = [], set()
        for number, row in rows:
            data, errors = self._clean(row)
            sku = data.get("sku")
            if sku and sku in seen:
                errors.append("sku_repeated")
            seen.add(sku)
            action = "update" if sku in known_skus else "create"
            if not errors and not dry_run:
                try:
                    with transaction.atomic():
                        self._write(store=store, data=data, categories=categories)
                except DomainError as exc:
                    errors.append(getattr(exc, "code", None) or "invalid")
                    # A category created by the failed row was rolled back too.
                    categories = self._categories(store)
            results.append(
                {
                    "row": number,
                    "name": str(row.get("name") or "")[:255],
                    "sku": str(row.get("sku") or "")[:100],
                    "price": str(row.get("price") or "")[:32],
                    "action": "error" if errors else action,
                    "errors": errors,
                }
            )
        count = {k: sum(r["action"] == k for r in results) for k in ("create", "update", "error")}
        return {"dry_run": dry_run, "total": len(results), "summary": count, "rows": results}

    @staticmethod
    def _categories(store) -> dict[str, Category]:
        return {
            label.strip().lower(): category
            for category in Category.all_objects.filter(store=store, is_deleted=False)
            for label in (category.name, category.name_en)
            if label
        }

    # --- Reading ---
    def _read(self, file) -> list[tuple[int, dict]]:
        if file is None:
            raise _fail("No file provided.", "no_file")
        if file.size > MAX_BYTES:
            raise _fail("The file is larger than 2 MB.", "file_too_large")
        raw = file.read()
        name = (file.name or "").lower()
        if name.endswith(".xlsx"):
            table = self._xlsx(raw)
        elif name.endswith(".csv"):
            table = self._csv(raw)
        else:
            raise _fail("Use a .csv or .xlsx file.", "unsupported_file")

        header = next(table, None) or []
        keys = [_ALIASES.get(str(h or "").strip().lower()) for h in header]
        missing = [k for k in _REQUIRED if k not in keys]
        if missing:
            raise _fail(f"Missing columns: {', '.join(missing)}.", "missing_columns")
        rows = []
        for number, values in enumerate(table, start=2):
            # A tiny file can claim a row number in the millions; the reader then
            # hands back every empty row before it.
            if number > MAX_ROWS * 5:
                raise _fail(f"At most {MAX_ROWS} products per file.", "too_many_rows")
            row = {k: v for k, v in zip(keys, values, strict=False) if k}
            if not any(str(v or "").strip() for v in row.values()):
                continue
            if len(rows) >= MAX_ROWS:
                raise _fail(f"At most {MAX_ROWS} products per file.", "too_many_rows")
            rows.append((number, row))
        if not rows:
            raise _fail("The file has no products.", "empty_file")
        return rows

    @staticmethod
    def _csv(raw: bytes):
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            # Excel on Arabic Windows saves CSV in this code page.
            text = raw.decode("cp1256", errors="replace")
        first_line = text.split("\n", 1)[0]
        delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
        try:
            yield from csv.reader(io.StringIO(text), delimiter=delimiter)
        except csv.Error as exc:
            raise _fail("The CSV file could not be read.", "unreadable_file") from exc

    @staticmethod
    def _xlsx(raw: bytes):
        from openpyxl import load_workbook

        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                if sum(i.file_size for i in archive.infolist()) > MAX_UNPACKED_BYTES:
                    raise _fail("The Excel file is too large.", "file_too_large")
            book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
            yield from book.active.iter_rows(values_only=True)
        except ValidationError:
            raise
        except Exception as exc:
            raise _fail("The Excel file could not be read.", "unreadable_file") from exc

    # --- Validating one row ---
    @staticmethod
    def _text(value) -> str:
        # Excel hands whole numbers back as floats: 1001.0 → "1001".
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return str(value if value is not None else "").strip()

    def _money(self, value) -> Decimal | None:
        text = self._text(value).translate(_DIGITS)
        if re.fullmatch(r"\d+,\d{1,2}", text):
            text = text.replace(",", ".")  # 12,50 is twelve and a half, not 1250
        text = text.replace(",", "")
        if not text:
            return None
        amount = Decimal(text)
        if not amount.is_finite() or not 0 <= amount <= MAX_PRICE:
            raise InvalidOperation
        return amount.quantize(Decimal("0.01"))

    def _clean(self, row: dict) -> tuple[dict, list[str]]:
        errors: list[str] = []
        data = {k: self._text(row.get(k)) for k in ("name", "name_en", "description", "category")}
        data["sku"] = self._text(row.get("sku"))
        if not data["name"]:
            errors.append("name_required")
        if not data["sku"]:
            errors.append("sku_required")
        if len(data["name"]) > 255 or len(data["name_en"]) > 255 or len(data["sku"]) > 100:
            errors.append("text_too_long")
        for field in ("price", "compare_at_price"):
            try:
                data[field] = self._money(row.get(field))
            except InvalidOperation:
                errors.append(f"{field}_invalid")
                data[field] = None
        if data["price"] is None and "price_invalid" not in errors:
            errors.append("price_required")
        data["stock"] = None
        stock = self._text(row.get("stock")).translate(_DIGITS)
        if stock:
            if stock.isdecimal() and len(stock) <= 7:
                data["stock"] = int(stock)
            else:
                errors.append("stock_invalid")
        status = self._text(row.get("status")).lower()
        if status in _STATUSES:
            data["status"] = _STATUSES[status] if status else None
        else:
            errors.append("status_invalid")
        return data, errors

    # --- Writing one row ---
    def _write(self, *, store, data: dict, categories: dict) -> None:
        catalog = CatalogService()
        category = None
        if data["category"]:
            key = data["category"].lower()
            if key not in categories:
                categories[key] = catalog.create_category(
                    store=store, data={"name": data["category"][:255]}
                )
            category = categories[key]

        product_data = {"name": data["name"]}
        for field in ("name_en", "description"):
            if data[field]:
                product_data[field] = data[field]
        if category is not None:
            product_data["category"] = category
        variant_data = {"price": data["price"]}
        if data["compare_at_price"] is not None:
            variant_data["compare_at_price"] = data["compare_at_price"]
        if data["stock"] is not None:
            variant_data["stock_quantity"] = data["stock"]

        variant = (
            ProductVariant.all_objects.filter(store=store, sku=data["sku"], is_deleted=False)
            .select_related("product")
            .first()
        )
        if variant is not None:
            if data["status"]:
                product_data["status"] = data["status"]
            catalog.update_product(instance=variant.product, data=product_data)
            catalog.update_variant(instance=variant, data=variant_data)
            return
        product: Product = catalog.create_product(
            store=store, data={**product_data, "status": data["status"] or ProductStatus.DRAFT}
        )
        catalog.create_variant(
            store=store, product=product, data={"sku": data["sku"], **variant_data}
        )
