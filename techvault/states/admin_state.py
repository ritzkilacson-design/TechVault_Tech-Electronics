"""Admin Inventory Management, Order Logs, Real-Time Sync, and Analytics State."""

from __future__ import annotations

import asyncio
import os
import re
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import reflex as rx
from sqlmodel import desc, select

from techvault.logging_config import logger
from techvault.models import (
    Order,
    OrderRecord,
    Product,
    ProductItem,
    get_session,
    init_db,
    order_to_dto,
    product_to_dto,
    utc_now_str,
)
from techvault.states.base import BaseState


PRODUCT_CATEGORIES: list[str] = [
    "Peripherals",
    "Audio",
    "Computing",
    "Displays",
    "Accessories",
    "Networking",
]


class AdminState(BaseState):
    """Admin dashboard state with full CRUD, dynamic stock tags, and live sync."""

    # Active dashboard view tab: "inventory" | "orders" | "analytics"
    active_tab: str = "inventory"

    # Loaded datasets (lean Pydantic DTOs)
    products: list[ProductItem] = []
    orders: list[OrderRecord] = []

    # Filtering & debounced search
    search_query: str = ""
    category_filter: str = "All"
    status_filter: str = "All"
    show_archived: bool = False
    order_status_filter: str = "All"

    # Create / Edit Product Modal State
    product_modal_open: bool = False
    editing_product_id: int = 0
    form_name: str = ""
    form_sku: str = ""
    form_category: str = "Peripherals"
    form_description: str = ""
    form_image_url: str = ""
    uploading_image: bool = False
    form_price: str = "0.00"
    form_stock: str = "10"
    form_low_threshold: str = "8"
    form_overstock_threshold: str = "50"
    form_status_override: str = "auto"
    form_error: str = ""

    # Delete Confirmation Modal State
    delete_modal_open: bool = False
    delete_target_id: int = 0
    delete_target_name: str = ""

    # Real-Time Sync & Async Health Check State
    live_sync_enabled: bool = True
    is_syncing: bool = False
    last_synced_at: str = "—"
    sync_error: str = ""

    health_status: str = "Idle"
    health_latency_ms: int = 0
    health_checking: bool = False
    health_error: str = ""

    # Backend-only vars (never serialized over WebSocket!)
    _sync_loop_running: bool = False
    _last_fingerprint: str = ""

    # ------------------------------------------------------------------
    # Cached Computed Vars (Performance & State Optimization)
    # ------------------------------------------------------------------

    @rx.var(cache=True)
    def filtered_products(self) -> list[ProductItem]:
        q = self.search_query.strip().lower()
        result: list[ProductItem] = []
        for item in self.products:
            if not self.show_archived and item.is_archived:
                continue
            if self.show_archived and not item.is_archived:
                continue
            if self.category_filter != "All" and item.category != self.category_filter:
                continue
            if self.status_filter != "All" and item.computed_status != self.status_filter:
                continue
            if q and (
                q not in item.name.lower()
                and q not in item.sku.lower()
                and q not in item.category.lower()
                and q not in item.description.lower()
            ):
                continue
            result.append(item)
        return result

    @rx.var(cache=True)
    def active_product_count(self) -> int:
        return sum(1 for p in self.products if not p.is_archived)

    @rx.var(cache=True)
    def archived_product_count(self) -> int:
        return sum(1 for p in self.products if p.is_archived)

    @rx.var(cache=True)
    def low_stock_count(self) -> int:
        return sum(
            1
            for p in self.products
            if not p.is_archived and p.computed_status in ("Low Stock", "Out of Stock")
        )

    @rx.var(cache=True)
    def overstock_count(self) -> int:
        return sum(
            1
            for p in self.products
            if not p.is_archived and p.computed_status == "Overstock"
        )

    @rx.var(cache=True)
    def total_inventory_value(self) -> str:
        val = sum(p.price * p.stock for p in self.products if not p.is_archived)
        return f"₱{val:,.2f}"

    @rx.var(cache=True)
    def total_revenue(self) -> str:
        rev = sum(o.total_amount for o in self.orders)
        return f"₱{rev:,.2f}"

    @rx.var(cache=True)
    def total_orders_count(self) -> int:
        return len(self.orders)

    @rx.var(cache=True)
    def pending_orders_count(self) -> int:
        return sum(1 for o in self.orders if o.status == "Pending")

    @rx.var(cache=True)
    def confirmed_orders_count(self) -> int:
        return sum(1 for o in self.orders if o.status == "Confirmed")

    @rx.var(cache=True)
    def completed_orders_count(self) -> int:
        return sum(1 for o in self.orders if o.status == "Completed")

    @rx.var(cache=True)
    def filtered_orders(self) -> list[OrderRecord]:
        if self.order_status_filter == "All":
            return self.orders
        return [o for o in self.orders if o.status == self.order_status_filter]

    @rx.var(cache=True)
    def stock_chart_data(self) -> list[dict[str, Any]]:
        """Live data for BarChart: Stock vs Low-Stock Threshold per active item."""
        data: list[dict[str, Any]] = []
        for p in self.products:
            if p.is_archived:
                continue
            short_name = p.name[:16] + "…" if len(p.name) > 16 else p.name
            data.append(
                {
                    "name": short_name,
                    "stock": p.stock,
                    "threshold": p.low_stock_threshold,
                }
            )
        return data[:10]

    @rx.var(cache=True)
    def category_chart_data(self) -> list[dict[str, Any]]:
        """Live data for PieChart: Active stock units by category."""
        palette = ["#ef4444", "#f87171", "#fb7185", "#f97316", "#fda4af", "#e11d48"]
        buckets: dict[str, int] = {}
        for p in self.products:
            if p.is_archived:
                continue
            buckets[p.category] = buckets.get(p.category, 0) + p.stock
        return [
            {
                "name": cat,
                "value": qty,
                "fill": palette[idx % len(palette)],
            }
            for idx, (cat, qty) in enumerate(sorted(buckets.items()))
        ]

    @rx.var(cache=True)
    def revenue_chart_data(self) -> list[dict[str, Any]]:
        """Live data for AreaChart: Revenue per recent order (chronological)."""
        chronological = list(reversed(self.orders[:15]))
        return [
            {
                "order": o.order_code,
                "revenue": round(o.total_amount, 2),
                "items": o.item_count,
            }
            for o in chronological
        ]

    # ------------------------------------------------------------------
    # Data Loading & Fingerprint Helper
    # ------------------------------------------------------------------

    def _compute_db_snapshot(self) -> tuple[list[ProductItem], list[OrderRecord], str]:
        """Read current products and orders from SQLite and build a change fingerprint."""
        init_db()
        with get_session() as session:
            db_products = session.exec(select(Product).order_by(Product.id)).all()
            db_orders = session.exec(select(Order).order_by(desc(Order.id))).all()
            prod_dtos = [product_to_dto(p) for p in db_products]
            ord_dtos = [order_to_dto(o) for o in db_orders]

        fp_parts = [
            f"{p.id}:{p.stock}:{p.price}:{p.status_override}:{int(p.is_archived)}:{p.name}:{p.image_url}"
            for p in prod_dtos
        ]
        fp_orders = "|O:" + ",".join(f"{o.id}:{o.status}" for o in ord_dtos)
        return prod_dtos, ord_dtos, ";".join(fp_parts) + fp_orders

    @rx.event
    def load_admin_data(self) -> None:
        """Load inventory and orders immediately when /admin mounts."""
        if not self._verify_session_token() or self.auth_role != "admin":
            return
        prods, ords, fp = self._compute_db_snapshot()
        self.products = prods
        self.orders = ords
        self._last_fingerprint = fp
        self.last_synced_at = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
        self.sync_error = ""

    # ------------------------------------------------------------------
    # Non-Blocking Real-Time Sync Background Task (async with self:)
    # ------------------------------------------------------------------

    @rx.event(background=True)
    async def start_live_sync(self):
        """Continuously sync inventory & order updates without page refresh."""
        async with self:
            if not self.is_admin_authenticated or self._sync_loop_running:
                return
            self._sync_loop_running = True

        try:
            while True:
                await asyncio.sleep(2.0)
                async with self:
                    if not self.is_admin_authenticated or not self.live_sync_enabled:
                        self._sync_loop_running = False
                        return
                    prev_fp = self._last_fingerprint
                    prev_order_count = len(self.orders)

                # Run DB read outside the state lock to keep UI non-blocking
                try:
                    prods, ords, fp = self._compute_db_snapshot()
                except Exception as exc:
                    async with self:
                        self.sync_error = f"Sync error: {exc}"
                    logger.error("Admin live sync DB error: %s", exc)
                    continue

                if fp != prev_fp:
                    async with self:
                        self.products = prods
                        self.orders = ords
                        self._last_fingerprint = fp
                        self.last_synced_at = datetime.now(timezone.utc).strftime(
                            "%H:%M:%S UTC"
                        )
                        self.sync_error = ""
                        new_orders = len(ords) - prev_order_count
                    if new_orders > 0:
                        yield rx.toast.info(
                            f"New customer checkout received! ({ords[0].order_code} — ₱{ords[0].total_amount:,.2f})"
                        )
        finally:
            async with self:
                self._sync_loop_running = False

    @rx.event
    def toggle_live_sync(self):
        """Enable or pause background real-time polling."""
        self.live_sync_enabled = not self.live_sync_enabled
        if self.live_sync_enabled:
            return AdminState.start_live_sync

    @rx.event(background=True)
    async def check_system_health(self):
        """Async httpx probe to /api/health with loading & error guards."""
        async with self:
            if self.health_checking:
                return
            self.health_checking = True
            self.health_error = ""

        cfg = rx.config.get_config()
        base_api = (
            os.getenv("API_URL")
            or getattr(cfg, "api_url", None)
            or "http://localhost:8000"
        )
        target_url = os.getenv("HEALTH_PING_URL") or (
            base_api.rstrip("/") + "/api/health"
        )
        t0 = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(target_url)
                elapsed_ms = int((time.perf_counter() - t0) * 1000)
                resp.raise_for_status()
                payload = resp.json()
                status_str = str(payload.get("status", "healthy")).title()
            async with self:
                self.health_status = f"{status_str} (DB: {payload.get('database', 'ok')})"
                self.health_latency_ms = elapsed_ms
                self.health_checking = False
        except Exception as exc:
            elapsed_ms = int((time.perf_counter() - t0) * 1000)
            logger.warning("Health probe to %s failed: %s", target_url, exc)
            async with self:
                self.health_status = "Degraded"
                self.health_latency_ms = elapsed_ms
                self.health_error = f"Probe failed: {type(exc).__name__}"
                self.health_checking = False

    # ------------------------------------------------------------------
    # Navigation & Filter Controls
    # ------------------------------------------------------------------

    @rx.event
    def set_active_tab(self, tab: str | list[str]) -> None:
        val = tab[0] if isinstance(tab, list) and tab else str(tab)
        if val in ("inventory", "orders", "analytics"):
            self.active_tab = val

    @rx.event
    def set_search_query(self, value: str) -> None:
        self.search_query = value

    @rx.event
    def set_category_filter(self, value: str) -> None:
        self.category_filter = value

    @rx.event
    def set_status_filter(self, value: str) -> None:
        self.status_filter = value

    @rx.event
    def toggle_show_archived(self, checked: bool) -> None:
        self.show_archived = checked

    @rx.event
    def set_order_status_filter(self, value: str | list[str]) -> None:
        val = value[0] if isinstance(value, list) and value else str(value)
        if val in ("All", "Pending", "Confirmed", "Completed"):
            self.order_status_filter = val

    @rx.event
    def update_order_status(self, order_id: int, new_status: str):
        """Transition an order between Pending, Confirmed, and Completed."""
        if not self.is_admin_authenticated:
            return rx.toast.error("Admin privileges required.")
        if new_status not in ("Pending", "Confirmed", "Completed"):
            return
        init_db()
        with get_session() as session:
            ord_row = session.get(Order, order_id)
            if ord_row is None:
                return rx.toast.error("Order not found.")
            ord_row.status = new_status
            code = ord_row.order_code
            session.add(ord_row)
            session.commit()
        self.load_admin_data()
        logger.info(
            "Admin '%s' updated order %s status to %s.",
            self.auth_username,
            code,
            new_status,
        )
        return rx.toast.success(f"Order {code} marked as {new_status}.")

    # ------------------------------------------------------------------
    # Product CRUD Modals & Operations
    # ------------------------------------------------------------------

    @rx.event
    def set_product_modal_open(self, value: bool) -> None:
        self.product_modal_open = value
        if not value:
            self.form_error = ""

    @rx.event
    def set_form_name(self, value: str) -> None:
        self.form_name = value

    @rx.event
    def set_form_sku(self, value: str) -> None:
        self.form_sku = value

    @rx.event
    def set_form_category(self, value: str) -> None:
        self.form_category = value

    @rx.event
    def set_form_description(self, value: str) -> None:
        self.form_description = value

    @rx.event
    def set_form_image_url(self, value: str) -> None:
        self.form_image_url = value

    @rx.event
    def clear_form_image(self) -> None:
        self.form_image_url = ""

    @rx.event
    async def handle_product_image_upload(self, files: list[rx.UploadFile]):
        """Save an uploaded product photo to Reflex's upload directory."""
        if not self.is_admin_authenticated:
            return rx.toast.error("Admin privileges required.")
        if not files:
            return
        self.uploading_image = True
        self.form_error = ""
        try:
            file = files[0]
            data = await file.read()
            if len(data) > 5 * 1024 * 1024:
                self.form_error = "Image file must be under 5 MB."
                self.uploading_image = False
                return

            orig_name = file.filename or "product.png"
            ext = Path(orig_name).suffix.lower()
            if ext not in (".png", ".jpg", ".jpeg", ".webp", ".gif"):
                self.form_error = "Please upload a PNG, JPG, WEBP, or GIF image."
                self.uploading_image = False
                return

            safe_stem = re.sub(r"[^a-zA-Z0-9_-]", "_", Path(orig_name).stem)[:32]
            filename = f"prod_{secrets.token_hex(6)}_{safe_stem}{ext}"
            upload_dir = rx.get_upload_dir()
            upload_dir.mkdir(parents=True, exist_ok=True)
            (upload_dir / filename).write_bytes(data)

            self.form_image_url = filename
            self.uploading_image = False
            return rx.toast.success("Product photo uploaded!")
        except Exception as exc:
            logger.error("Product photo upload failed: %s", exc)
            self.form_error = "Failed to upload photo. Please try again."
            self.uploading_image = False

    @rx.event
    def set_form_price(self, value: str) -> None:
        self.form_price = value

    @rx.event
    def set_form_stock(self, value: str) -> None:
        self.form_stock = value

    @rx.event
    def set_form_low_threshold(self, value: str) -> None:
        self.form_low_threshold = value

    @rx.event
    def set_form_overstock_threshold(self, value: str) -> None:
        self.form_overstock_threshold = value

    @rx.event
    def set_form_status_override(self, value: str) -> None:
        self.form_status_override = value

    @rx.event
    def open_add_modal(self) -> None:
        self.editing_product_id = 0
        self.form_name = ""
        self.form_sku = ""
        self.form_category = "Peripherals"
        self.form_description = ""
        self.form_image_url = ""
        self.form_price = ""
        self.form_stock = "15"
        self.form_low_threshold = "8"
        self.form_overstock_threshold = "50"
        self.form_status_override = "auto"
        self.form_error = ""
        self.product_modal_open = True

    @rx.event
    def open_edit_modal(self, product_id: int) -> None:
        target = next((p for p in self.products if p.id == product_id), None)
        if target is None:
            return
        self.editing_product_id = target.id
        self.form_name = target.name
        self.form_sku = target.sku
        self.form_category = target.category
        self.form_description = target.description
        self.form_image_url = target.image_url
        self.form_price = f"{target.price:.2f}"
        self.form_stock = str(target.stock)
        self.form_low_threshold = str(target.low_stock_threshold)
        self.form_overstock_threshold = str(target.overstock_threshold)
        self.form_status_override = target.status_override
        self.form_error = ""
        self.product_modal_open = True

    @rx.event
    def close_product_modal(self) -> None:
        self.product_modal_open = False
        self.form_error = ""

    @rx.event
    def save_product(self):
        """Create or update a Product record in SQLite."""
        if not self.is_admin_authenticated:
            return rx.toast.error("Admin privileges required.")

        name = self.form_name.strip()
        sku = self.form_sku.strip().upper()
        category = self.form_category.strip() or "Peripherals"
        description = self.form_description.strip()
        image_url = self.form_image_url.strip()
        override = self.form_status_override or "auto"

        if not name:
            self.form_error = "Product name is required."
            return

        try:
            price = round(float(self.form_price), 2)
            if price < 0:
                raise ValueError
        except ValueError:
            self.form_error = "Price must be a valid non-negative number."
            return

        try:
            stock = int(self.form_stock)
            low_t = int(self.form_low_threshold)
            over_t = int(self.form_overstock_threshold)
            if stock < 0 or low_t < 0 or over_t <= low_t:
                raise ValueError
        except ValueError:
            self.form_error = (
                "Stock and thresholds must be valid integers (Overstock > Low Stock)."
            )
            return

        init_db()
        with get_session() as session:
            if self.editing_product_id == 0:
                new_prod = Product(
                    name=name,
                    sku=sku or f"TV-{int(time.time()) % 10000:04d}",
                    category=category,
                    description=description,
                    image_url=image_url,
                    price=price,
                    stock=stock,
                    low_stock_threshold=low_t,
                    overstock_threshold=over_t,
                    status_override=override,
                    updated_at=utc_now_str(),
                )
                session.add(new_prod)
                session.commit()
                msg = f"Added '{name}' to inventory."
                logger.info("Admin '%s' created product '%s'.", self.auth_username, name)
            else:
                prod = session.get(Product, self.editing_product_id)
                if prod is None:
                    self.form_error = "Product not found."
                    return
                prod.name = name
                prod.sku = sku or prod.sku
                prod.category = category
                prod.description = description
                prod.image_url = image_url
                prod.price = price
                prod.stock = stock
                prod.low_stock_threshold = low_t
                prod.overstock_threshold = over_t
                prod.status_override = override
                prod.updated_at = utc_now_str()
                session.add(prod)
                session.commit()
                msg = f"Updated '{name}'."
                logger.info(
                    "Admin '%s' updated product #%d '%s'.",
                    self.auth_username,
                    self.editing_product_id,
                    name,
                )

        self.product_modal_open = False
        self.load_admin_data()
        return rx.toast.success(msg)

    @rx.event
    def adjust_stock(self, product_id: int, delta: int):
        """Quick inline restock / decrement action."""
        if not self.is_admin_authenticated:
            return
        init_db()
        with get_session() as session:
            prod = session.get(Product, product_id)
            if prod is None:
                return
            prod.stock = max(0, prod.stock + delta)
            prod.updated_at = utc_now_str()
            session.add(prod)
            session.commit()
        self.load_admin_data()

    @rx.event
    def update_status_override(self, product_id: int, new_override: str):
        """Manually tag or return an item to automatic stock threshold tagging."""
        if not self.is_admin_authenticated:
            return
        init_db()
        with get_session() as session:
            prod = session.get(Product, product_id)
            if prod is None:
                return
            prod.status_override = new_override
            prod.updated_at = utc_now_str()
            session.add(prod)
            session.commit()
            name = prod.name
        self.load_admin_data()
        label = new_override.replace("_", " ").title()
        return rx.toast.info(f"Tag for '{name}' set to {label}.")

    @rx.event
    def toggle_archive_product(self, product_id: int):
        """Archive or restore a product so it leaves/re-enters the User storefront."""
        if not self.is_admin_authenticated:
            return
        init_db()
        with get_session() as session:
            prod = session.get(Product, product_id)
            if prod is None:
                return
            prod.is_archived = not prod.is_archived
            prod.updated_at = utc_now_str()
            archived = prod.is_archived
            name = prod.name
            session.add(prod)
            session.commit()
        self.load_admin_data()
        action = "Archived" if archived else "Restored"
        return rx.toast.info(f"{action} '{name}'.")

    @rx.event
    def open_delete_modal(self, product_id: int, name: str) -> None:
        self.delete_target_id = product_id
        self.delete_target_name = name
        self.delete_modal_open = True

    @rx.event
    def close_delete_modal(self) -> None:
        self.delete_modal_open = False
        self.delete_target_id = 0
        self.delete_target_name = ""

    @rx.event
    def confirm_delete_product(self):
        """Permanently delete a product from the database."""
        if not self.is_admin_authenticated or self.delete_target_id == 0:
            return
        init_db()
        name = self.delete_target_name
        with get_session() as session:
            prod = session.get(Product, self.delete_target_id)
            if prod is not None:
                session.delete(prod)
                session.commit()
        self.delete_modal_open = False
        self.delete_target_id = 0
        self.delete_target_name = ""
        self.load_admin_data()
        logger.info("Admin '%s' permanently deleted product '%s'.", self.auth_username, name)
        return rx.toast.warning(f"Permanently deleted '{name}'.")
