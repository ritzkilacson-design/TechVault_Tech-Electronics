"""User Storefront, Shopping Cart, Stock Validation, and Checkout State."""

from __future__ import annotations

import asyncio
import json
import secrets
from datetime import datetime, timezone

import reflex as rx
from sqlmodel import desc, select

from techvault.logging_config import logger
from techvault.models import (
    CartItem,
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


class ShopState(BaseState):
    """Customer storefront browsing, shopping cart, and atomic checkout state."""

    active_tab: str = "store"  # "store" | "orders"

    # Active (non-archived) storefront catalog
    catalog: list[ProductItem] = []
    my_orders: list[OrderRecord] = []

    # Debounced search & category filter
    search_query: str = ""
    selected_category: str = "All"

    # Shopping Cart
    cart: list[CartItem] = []
    cart_drawer_open: bool = False

    # Checkout confirmation modal
    checkout_modal_open: bool = False
    last_order_code: str = ""
    last_order_total: str = "₱0.00"
    last_order_items_count: int = 0
    is_checking_out: bool = False

    # Backend-only vars (not sent over WebSocket)
    _shop_sync_running: bool = False
    _last_catalog_fp: str = ""

    # ------------------------------------------------------------------
    # Cached Computed Vars
    # ------------------------------------------------------------------

    @rx.var(cache=True)
    def filtered_catalog(self) -> list[ProductItem]:
        q = self.search_query.strip().lower()
        items: list[ProductItem] = []
        for p in self.catalog:
            if p.is_archived:
                continue
            if self.selected_category != "All" and p.category != self.selected_category:
                continue
            if q and (
                q not in p.name.lower()
                and q not in p.category.lower()
                and q not in p.description.lower()
                and q not in p.sku.lower()
            ):
                continue
            items.append(p)
        return items

    @rx.var(cache=True)
    def cart_item_count(self) -> int:
        return sum(item.quantity for item in self.cart)

    @rx.var(cache=True)
    def cart_subtotal_num(self) -> float:
        return round(sum(item.price * item.quantity for item in self.cart), 2)

    @rx.var(cache=True)
    def cart_tax_num(self) -> float:
        return round(self.cart_subtotal_num * 0.08, 2)

    @rx.var(cache=True)
    def cart_total_num(self) -> float:
        return round(self.cart_subtotal_num + self.cart_tax_num, 2)

    @rx.var(cache=True)
    def cart_subtotal_fmt(self) -> str:
        return f"₱{self.cart_subtotal_num:,.2f}"

    @rx.var(cache=True)
    def cart_tax_fmt(self) -> str:
        return f"₱{self.cart_tax_num:,.2f}"

    @rx.var(cache=True)
    def cart_total_fmt(self) -> str:
        return f"₱{self.cart_total_num:,.2f}"

    @rx.var(cache=True)
    def cart_qty_by_id(self) -> dict[int, int]:
        return {item.product_id: item.quantity for item in self.cart}

    # ------------------------------------------------------------------
    # Catalog & Order Loading + Live Background Sync
    # ------------------------------------------------------------------

    def _fetch_catalog_snapshot(self) -> tuple[list[ProductItem], str]:
        init_db()
        with get_session() as session:
            rows = session.exec(
                select(Product)
                .where(Product.is_archived == False)  # noqa: E712
                .order_by(Product.id)
            ).all()
            dtos = [product_to_dto(p) for p in rows]
        fp = ";".join(
            f"{p.id}:{p.stock}:{p.price}:{p.computed_status}:{p.name}:{p.image_url}"
            for p in dtos
        )
        return dtos, fp

    def _fetch_user_orders_snapshot(self, user_id: int) -> tuple[list[OrderRecord], str]:
        init_db()
        with get_session() as session:
            ord_rows = session.exec(
                select(Order)
                .where(Order.user_id == user_id)
                .order_by(desc(Order.id))
            ).all()
            dtos = [order_to_dto(o) for o in ord_rows]
        fp = ";".join(f"{o.id}:{o.status}" for o in dtos)
        return dtos, fp

    def _reconcile_cart_with_catalog(self, catalog: list[ProductItem]) -> None:
        """Keep cart max_stock and prices synced with live inventory."""
        by_id = {p.id: p for p in catalog}
        updated_cart: list[CartItem] = []
        for item in self.cart:
            live = by_id.get(item.product_id)
            if live is None or live.stock <= 0:
                continue
            clamped_qty = min(item.quantity, live.stock)
            updated_cart.append(
                CartItem(
                    product_id=live.id,
                    name=live.name,
                    sku=live.sku,
                    category=live.category,
                    image_url=live.image_url,
                    price=live.price,
                    quantity=clamped_qty,
                    max_stock=live.stock,
                    line_total=round(live.price * clamped_qty, 2),
                )
            )
        self.cart = updated_cart

    @rx.event
    def load_shop_data(self) -> None:
        """Load active storefront items and this customer's order history."""
        if not self._verify_session_token() or self.auth_role != "user":
            return
        dtos, fp = self._fetch_catalog_snapshot()
        ord_dtos, ord_fp = self._fetch_user_orders_snapshot(self.auth_user_id)
        self.catalog = dtos
        self.my_orders = ord_dtos
        self._last_catalog_fp = fp + "|" + ord_fp
        self._reconcile_cart_with_catalog(dtos)

    @rx.event(background=True)
    async def start_shop_sync(self):
        """Background sync so Admin product & order status changes reflect live."""
        async with self:
            if not self.is_user_authenticated or self._shop_sync_running:
                return
            self._shop_sync_running = True

        try:
            while True:
                await asyncio.sleep(2.5)
                async with self:
                    if not self.is_user_authenticated:
                        self._shop_sync_running = False
                        return
                    prev_fp = self._last_catalog_fp
                    uid = self.auth_user_id

                try:
                    dtos, fp = self._fetch_catalog_snapshot()
                    ord_dtos, ord_fp = self._fetch_user_orders_snapshot(uid)
                    combined_fp = fp + "|" + ord_fp
                except Exception as exc:
                    logger.warning("Shop live sync error: %s", exc)
                    continue

                if combined_fp != prev_fp:
                    async with self:
                        self.catalog = dtos
                        self.my_orders = ord_dtos
                        self._last_catalog_fp = combined_fp
                        self._reconcile_cart_with_catalog(dtos)
        finally:
            async with self:
                self._shop_sync_running = False

    # ------------------------------------------------------------------
    # Navigation & Filter Controls
    # ------------------------------------------------------------------

    @rx.event
    def set_active_tab(self, tab: str | list[str]) -> None:
        val = tab[0] if isinstance(tab, list) and tab else str(tab)
        if val in ("store", "orders"):
            self.active_tab = val

    @rx.event
    def set_search_query(self, value: str) -> None:
        self.search_query = value

    @rx.event
    def set_selected_category(self, category: str) -> None:
        self.selected_category = category

    @rx.event
    def toggle_cart_drawer(self, open_state: bool) -> None:
        self.cart_drawer_open = open_state

    @rx.event
    def close_checkout_modal(self) -> None:
        self.checkout_modal_open = False

    # ------------------------------------------------------------------
    # Shopping Cart Operations with Strict Stock Validation
    # ------------------------------------------------------------------

    @rx.event
    def add_to_cart(self, product_id: int):
        """Add an item to the cart, blocking quantities above available stock."""
        product = next((p for p in self.catalog if p.id == product_id), None)
        if product is None or product.is_archived:
            return rx.toast.error("This product is no longer available.")
        if product.stock <= 0:
            return rx.toast.warning(f"'{product.name}' is currently out of stock.")

        updated: list[CartItem] = []
        found = False
        for item in self.cart:
            if item.product_id == product_id:
                found = True
                if item.quantity >= product.stock:
                    return rx.toast.warning(
                        f"Only {product.stock} unit(s) of '{product.name}' available in stock."
                    )
                new_qty = item.quantity + 1
                updated.append(
                    CartItem(
                        product_id=item.product_id,
                        name=product.name,
                        sku=product.sku,
                        category=product.category,
                        image_url=product.image_url,
                        price=product.price,
                        quantity=new_qty,
                        max_stock=product.stock,
                        line_total=round(product.price * new_qty, 2),
                    )
                )
            else:
                updated.append(item)

        if not found:
            updated.append(
                CartItem(
                    product_id=product.id,
                    name=product.name,
                    sku=product.sku,
                    category=product.category,
                    image_url=product.image_url,
                    price=product.price,
                    quantity=1,
                    max_stock=product.stock,
                    line_total=round(product.price, 2),
                )
            )

        self.cart = updated
        return rx.toast.success(f"Added '{product.name}' to cart.")

    @rx.event
    def increment_cart_item(self, product_id: int):
        """Increment quantity in cart while enforcing available stock limit."""
        product = next((p for p in self.catalog if p.id == product_id), None)
        max_avail = product.stock if product else 0

        updated: list[CartItem] = []
        for item in self.cart:
            if item.product_id == product_id:
                if item.quantity >= max_avail:
                    return rx.toast.warning(
                        f"Maximum available stock ({max_avail}) reached for '{item.name}'."
                    )
                new_qty = item.quantity + 1
                updated.append(
                    CartItem(
                        product_id=item.product_id,
                        name=item.name,
                        sku=item.sku,
                        category=item.category,
                        image_url=item.image_url,
                        price=item.price,
                        quantity=new_qty,
                        max_stock=max_avail,
                        line_total=round(item.price * new_qty, 2),
                    )
                )
            else:
                updated.append(item)
        self.cart = updated

    @rx.event
    def decrement_cart_item(self, product_id: int) -> None:
        """Decrement quantity in cart (removes item if quantity reaches 0)."""
        updated: list[CartItem] = []
        for item in self.cart:
            if item.product_id == product_id:
                if item.quantity > 1:
                    new_qty = item.quantity - 1
                    updated.append(
                        CartItem(
                            product_id=item.product_id,
                            name=item.name,
                            sku=item.sku,
                            category=item.category,
                            image_url=item.image_url,
                            price=item.price,
                            quantity=new_qty,
                            max_stock=item.max_stock,
                            line_total=round(item.price * new_qty, 2),
                        )
                    )
            else:
                updated.append(item)
        self.cart = updated

    @rx.event
    def remove_from_cart(self, product_id: int):
        self.cart = [item for item in self.cart if item.product_id != product_id]
        return rx.toast.info("Removed item from cart.")

    @rx.event
    def clear_cart(self):
        self.cart = []
        return rx.toast.info("Cart cleared.")

    # ------------------------------------------------------------------
    # Atomic Checkout Flow (Immediate Stock Deduction + Order Log)
    # ------------------------------------------------------------------

    @rx.event
    def checkout(self):
        """Validate live stock, deduct inventory atomically, create Order, clear cart."""
        if not self.is_user_authenticated:
            return rx.toast.error("Please sign in to complete checkout.")
        if not self.cart:
            return rx.toast.warning("Your cart is empty.")

        self.is_checking_out = True
        init_db()

        try:
            with get_session() as session:
                # 1. Re-validate live stock from DB before committing
                line_items_payload = []
                subtotal = 0.0
                total_units = 0
                db_rows: list[tuple[Product, int]] = []

                for cart_item in self.cart:
                    prod = session.get(Product, cart_item.product_id)
                    if prod is None or prod.is_archived:
                        self.is_checking_out = False
                        self.load_shop_data()
                        return rx.toast.error(
                            f"'{cart_item.name}' is no longer available."
                        )
                    if cart_item.quantity > prod.stock:
                        self.is_checking_out = False
                        self.load_shop_data()
                        return rx.toast.error(
                            f"Insufficient stock for '{prod.name}' (only {prod.stock} left)."
                        )
                    db_rows.append((prod, cart_item.quantity))
                    line_sub = round(prod.price * cart_item.quantity, 2)
                    subtotal += line_sub
                    total_units += cart_item.quantity
                    line_items_payload.append(
                        {
                            "product_id": prod.id,
                            "name": prod.name,
                            "sku": prod.sku,
                            "price": prod.price,
                            "quantity": cart_item.quantity,
                            "subtotal": line_sub,
                        }
                    )

                # 2. Deduct stock immediately from main inventory
                now_str = utc_now_str()
                for prod, qty in db_rows:
                    prod.stock = prod.stock - qty
                    prod.updated_at = now_str
                    session.add(prod)

                # 3. Record Order for Admin real-time visibility & customer history
                tax = round(subtotal * 0.08, 2)
                grand_total = round(subtotal + tax, 2)
                order_code = f"ORD-{secrets.randbelow(9000) + 1000}"

                order_row = Order(
                    order_code=order_code,
                    user_id=self.auth_user_id,
                    username=self.auth_username,
                    total_amount=grand_total,
                    item_count=total_units,
                    items_json=json.dumps(line_items_payload),
                    status="Pending",
                    created_at=now_str,
                )
                session.add(order_row)
                session.commit()

            # 4. Clear cart & refresh storefront + order history
            self.cart = []
            self.cart_drawer_open = False
            self.last_order_code = order_code
            self.last_order_total = f"₱{grand_total:,.2f}"
            self.last_order_items_count = total_units
            self.checkout_modal_open = True
            self.is_checking_out = False
            self.load_shop_data()

            logger.info(
                "Checkout completed: %s by '%s' (%d units, PHP %.2f).",
                order_code,
                self.auth_username,
                total_units,
                grand_total,
            )
            return rx.toast.success(
                f"Order {order_code} placed! Total: ₱{grand_total:,.2f}"
            )
        except Exception as exc:
            self.is_checking_out = False
            logger.error("Checkout failed: %s", exc)
            return rx.toast.error("Checkout failed. Please try again.")
