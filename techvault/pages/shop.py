"""Customer Storefront, Cart, and Order History page (/shop) — Light Red Theme."""

from __future__ import annotations

import reflex as rx

from techvault.components.badges import order_status_badge
from techvault.components.cart_panel import (
    checkout_confirmation_modal,
    desktop_cart_sidebar,
    mobile_cart_drawer,
)
from techvault.components.navbar import shop_navbar
from techvault.components.product_cards import product_card
from techvault.models import OrderRecord
from techvault.states.admin_state import PRODUCT_CATEGORIES
from techvault.states.base import BaseState
from techvault.states.shop_state import ShopState


def _customer_order_row(order: OrderRecord) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.badge(order.order_code, color_scheme="red", variant="soft")
        ),
        rx.table.cell(rx.text(order.items_summary, size="2")),
        rx.table.cell(rx.text(order.item_count, size="2", weight="medium")),
        rx.table.cell(
            rx.text(
                f"₱{order.total_amount:,.2f}",
                size="2",
                weight="bold",
                color="#dc2626",
            )
        ),
        rx.table.cell(order_status_badge(order.status)),
        rx.table.cell(rx.text(order.created_at, size="1", color_scheme="gray")),
        align="center",
    )


def _storefront_view() -> rx.Component:
    return rx.vstack(
        rx.card(
            rx.flex(
                rx.box(
                    rx.debounce_input(
                        rx.input(
                            rx.input.slot(rx.icon("search", size=15)),
                            placeholder="Search keyboards, headphones, monitors, SSDs...",
                            value=ShopState.search_query,
                            on_change=ShopState.set_search_query,
                            width="100%",
                        ),
                        debounce_timeout=300,
                    ),
                    flex="1 1 260px",
                    min_width="200px",
                ),
                rx.select(
                    ["All", *PRODUCT_CATEGORIES],
                    value=ShopState.selected_category,
                    on_change=ShopState.set_selected_category,
                    size="2",
                ),
                rx.badge(
                    f"{ShopState.filtered_catalog.length()} products",
                    color_scheme="red",
                    variant="soft",
                    size="2",
                ),
                gap="3",
                align="center",
                wrap="wrap",
                width="100%",
            ),
            width="100%",
            padding="1rem",
            background="white",
            border="1px solid #fecaca",
        ),
        rx.flex(
            rx.box(
                rx.cond(
                    ShopState.filtered_catalog.length() > 0,
                    rx.grid(
                        rx.foreach(ShopState.filtered_catalog, product_card),
                        columns=rx.breakpoints(initial="1", sm="2", xl="3"),
                        spacing="4",
                        width="100%",
                    ),
                    rx.card(
                        rx.center(
                            rx.vstack(
                                rx.icon("search-x", size=34, color="#f87171"),
                                rx.text("No matching products found", weight="medium"),
                                rx.text(
                                    "Try clearing your search query or switching categories.",
                                    size="2",
                                    color_scheme="gray",
                                ),
                                spacing="2",
                                align="center",
                                padding_y="2.5rem",
                            ),
                            width="100%",
                        ),
                        width="100%",
                        background="white",
                        border="1px solid #fecaca",
                    ),
                ),
                flex="1 1 0%",
                min_width="0",
                width="100%",
            ),
            rx.box(
                desktop_cart_sidebar(),
                width="350px",
                flex_shrink="0",
                display=rx.breakpoints(initial="none", lg="block"),
            ),
            gap="5",
            align="start",
            width="100%",
        ),
        spacing="5",
        width="100%",
    )


def _my_orders_view() -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.heading("My Order History", size="5"),
            rx.text(
                "Track your orders live as the Admin moves them from Pending to Confirmed to Completed.",
                size="2",
                color_scheme="gray",
            ),
            rx.box(
                rx.cond(
                    ShopState.my_orders.length() > 0,
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                rx.table.column_header_cell("Order Code"),
                                rx.table.column_header_cell("Items"),
                                rx.table.column_header_cell("Units"),
                                rx.table.column_header_cell("Total"),
                                rx.table.column_header_cell("Status"),
                                rx.table.column_header_cell("Date"),
                            )
                        ),
                        rx.table.body(
                            rx.foreach(ShopState.my_orders, _customer_order_row)
                        ),
                        variant="surface",
                        size="2",
                        width="100%",
                    ),
                    rx.center(
                        rx.vstack(
                            rx.icon("receipt", size=34, color="#f87171"),
                            rx.text("No orders placed yet", weight="medium"),
                            rx.button(
                                "Browse Storefront",
                                size="2",
                                color_scheme="red",
                                on_click=lambda: ShopState.set_active_tab("store"),
                                cursor="pointer",
                            ),
                            spacing="3",
                            align="center",
                            padding_y="2.5rem",
                        ),
                        width="100%",
                    ),
                ),
                width="100%",
                overflow_x="auto",
            ),
            spacing="3",
            width="100%",
        ),
        width="100%",
        padding="1.25rem",
        background="white",
        border="1px solid #fecaca",
    )


def _shop_content() -> rx.Component:
    return rx.box(
        shop_navbar(),
        rx.vstack(
            rx.cond(
                ShopState.active_tab == "orders",
                _my_orders_view(),
                _storefront_view(),
            ),
            spacing="5",
            width="100%",
            max_width="1400px",
            margin="0 auto",
            padding_x=rx.breakpoints(initial="1rem", md="2rem"),
            padding_y="1.5rem",
        ),
        mobile_cart_drawer(),
        checkout_confirmation_modal(),
        width="100%",
        min_height="100vh",
        overflow_x="hidden",
        background="linear-gradient(180deg, #fff5f5 0%, #fef2f2 45%, #ffffff 100%)",
    )


def shop_page() -> rx.Component:
    """Strictly protected Customer storefront page."""
    return rx.cond(
        BaseState.is_user_authenticated,
        _shop_content(),
        rx.center(
            rx.vstack(
                rx.spinner(size="3", color_scheme="red"),
                rx.text("Verifying Customer session...", size="2", color_scheme="gray"),
                spacing="3",
                align="center",
            ),
            min_height="100vh",
            width="100%",
            background="linear-gradient(180deg, #fff5f5 0%, #fef2f2 50%, #ffffff 100%)",
        ),
    )
