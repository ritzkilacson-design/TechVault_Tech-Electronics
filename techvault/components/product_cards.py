"""Storefront product cards with product photos and Light Red Theme."""

from __future__ import annotations

import reflex as rx

from techvault.components.badges import resolve_image_src, stock_status_badge
from techvault.models import ProductItem
from techvault.states.shop_state import ShopState


def _category_icon(category: rx.Var[str], size: int = 16) -> rx.Component:
    return rx.match(
        category,
        ("Audio", rx.icon("headphones", size=size)),
        ("Peripherals", rx.icon("keyboard", size=size)),
        ("Computing", rx.icon("cpu", size=size)),
        ("Displays", rx.icon("monitor", size=size)),
        ("Networking", rx.icon("wifi", size=size)),
        rx.icon("plug", size=size),
    )


def product_card(item: ProductItem) -> rx.Component:
    """Responsive storefront card displaying product photo, price, stock, and add-to-cart."""
    in_cart_qty = ShopState.cart_qty_by_id.get(item.id, 0)
    at_limit = (item.stock <= 0) | (in_cart_qty >= item.stock)

    return rx.card(
        rx.vstack(
            # Product Photo Banner (with clean light-red placeholder if no photo uploaded yet)
            rx.box(
                rx.cond(
                    item.image_url != "",
                    rx.image(
                        src=resolve_image_src(item.image_url),
                        width="100%",
                        height="165px",
                        object_fit="cover",
                        border_radius="10px",
                    ),
                    rx.center(
                        rx.vstack(
                            rx.box(
                                _category_icon(item.category, size=32),
                                color="#ef4444",
                            ),
                            rx.text(item.category, size="1", color="#dc2626"),
                            spacing="1",
                            align="center",
                        ),
                        width="100%",
                        height="165px",
                        border_radius="10px",
                        background="linear-gradient(135deg, #fff1f2 0%, #fee2e2 100%)",
                        border="1px solid #fecaca",
                    ),
                ),
                width="100%",
                overflow="hidden",
                border_radius="10px",
            ),
            # Header: category pill + stock status badge
            rx.hstack(
                rx.badge(
                    _category_icon(item.category),
                    item.category,
                    color_scheme="red",
                    variant="soft",
                    radius="full",
                    size="1",
                ),
                stock_status_badge(item.computed_status),
                justify="between",
                align="center",
                width="100%",
                wrap="wrap",
                gap="2",
            ),
            # Product title & SKU
            rx.vstack(
                rx.heading(
                    item.name,
                    size="4",
                    weight="bold",
                    line_height="1.3",
                ),
                rx.text(item.sku, size="1", color_scheme="gray"),
                spacing="1",
                align="start",
                width="100%",
            ),
            # Description
            rx.text(
                item.description,
                size="2",
                color_scheme="gray",
                line_height="1.45",
                flex_grow="1",
            ),
            rx.divider(width="100%"),
            # Price + available stock
            rx.hstack(
                rx.vstack(
                    rx.text("Price", size="1", color_scheme="gray"),
                    rx.text(
                        f"₱{item.price:.2f}",
                        size="5",
                        weight="bold",
                        color="#dc2626",
                    ),
                    spacing="0",
                    align="start",
                ),
                rx.vstack(
                    rx.text("Available", size="1", color_scheme="gray"),
                    rx.text(
                        f"{item.stock} units",
                        size="2",
                        weight="medium",
                        color_scheme=rx.cond(item.stock <= 0, "red", "gray"),
                    ),
                    spacing="0",
                    align="end",
                ),
                justify="between",
                align="center",
                width="100%",
            ),
            # Add to Cart CTA
            rx.button(
                rx.icon("shopping-bag", size=15),
                rx.cond(
                    item.stock <= 0,
                    "Out of Stock",
                    rx.cond(
                        in_cart_qty >= item.stock,
                        f"Max in Cart ({in_cart_qty})",
                        rx.cond(
                            in_cart_qty > 0,
                            f"Add Another ({in_cart_qty} in cart)",
                            "Add to Cart",
                        ),
                    ),
                ),
                width="100%",
                size="2",
                color_scheme=rx.cond(at_limit, "gray", "red"),
                variant=rx.cond(at_limit, "soft", "solid"),
                disabled=at_limit,
                on_click=lambda: ShopState.add_to_cart(item.id),
                cursor=rx.cond(at_limit, "not-allowed", "pointer"),
            ),
            spacing="3",
            align="start",
            height="100%",
            width="100%",
        ),
        width="100%",
        padding="1.1rem",
        background="white",
        border="1px solid #fecaca",
        transition="transform 0.15s ease, box-shadow 0.15s ease",
        _hover={
            "transform": "translateY(-2px)",
            "box_shadow": "0 10px 26px -8px rgba(239, 68, 68, 0.22)",
        },
    )
