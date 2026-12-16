"""Shopping cart panel, mobile drawer, and checkout confirmation modal (Light Red Theme)."""

from __future__ import annotations

import reflex as rx

from techvault.components.badges import resolve_image_src
from techvault.models import CartItem
from techvault.states.shop_state import ShopState


def _cart_item_row(item: CartItem) -> rx.Component:
    return rx.box(
        rx.vstack(
            rx.hstack(
                rx.cond(
                    item.image_url != "",
                    rx.image(
                        src=resolve_image_src(item.image_url),
                        width="40px",
                        height="40px",
                        object_fit="cover",
                        border_radius="8px",
                        border="1px solid #fecaca",
                        flex_shrink="0",
                    ),
                    rx.center(
                        rx.icon("package", size=16, color="#ef4444"),
                        width="40px",
                        height="40px",
                        border_radius="8px",
                        background="#fee2e2",
                        flex_shrink="0",
                    ),
                ),
                rx.vstack(
                    rx.text(item.name, size="2", weight="medium", line_height="1.3"),
                    rx.text(
                        f"₱{item.price:.2f} each · {item.max_stock} left",
                        size="1",
                        color_scheme="gray",
                    ),
                    spacing="0",
                    align="start",
                    flex_grow="1",
                ),
                rx.icon_button(
                    rx.icon("trash-2", size=14),
                    size="1",
                    variant="ghost",
                    color_scheme="red",
                    on_click=lambda: ShopState.remove_from_cart(item.product_id),
                    cursor="pointer",
                ),
                justify="between",
                align="start",
                width="100%",
                gap="2",
            ),
            rx.hstack(
                rx.hstack(
                    rx.icon_button(
                        rx.icon("minus", size=13),
                        size="1",
                        variant="soft",
                        color_scheme="gray",
                        on_click=lambda: ShopState.decrement_cart_item(item.product_id),
                        cursor="pointer",
                    ),
                    rx.text(
                        item.quantity,
                        size="2",
                        weight="bold",
                        min_width="24px",
                        text_align="center",
                    ),
                    rx.icon_button(
                        rx.icon("plus", size=13),
                        size="1",
                        variant="soft",
                        color_scheme="red",
                        disabled=item.quantity >= item.max_stock,
                        on_click=lambda: ShopState.increment_cart_item(item.product_id),
                        cursor="pointer",
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.text(
                    f"₱{item.line_total:.2f}",
                    size="2",
                    weight="bold",
                    color="#b91c1c",
                ),
                justify="between",
                align="center",
                width="100%",
            ),
            spacing="2",
            width="100%",
        ),
        padding="0.75rem",
        border_radius="10px",
        border="1px solid #fecaca",
        background="#fff5f5",
        width="100%",
    )


def cart_content() -> rx.Component:
    """Reusable cart body used in both the desktop sidebar and mobile drawer."""
    return rx.vstack(
        rx.hstack(
            rx.hstack(
                rx.icon("shopping-cart", size=18, color="#dc2626"),
                rx.heading("Shopping Cart", size="4"),
                rx.badge(
                    ShopState.cart_item_count,
                    color_scheme="red",
                    variant="soft",
                    radius="full",
                ),
                spacing="2",
                align="center",
            ),
            rx.cond(
                ShopState.cart_item_count > 0,
                rx.button(
                    "Clear",
                    size="1",
                    variant="ghost",
                    color_scheme="red",
                    on_click=ShopState.clear_cart,
                    cursor="pointer",
                ),
            ),
            justify="between",
            align="center",
            width="100%",
        ),
        rx.divider(width="100%"),
        rx.cond(
            ShopState.cart.length() > 0,
            rx.vstack(
                rx.vstack(
                    rx.foreach(ShopState.cart, _cart_item_row),
                    spacing="2",
                    width="100%",
                    max_height="380px",
                    overflow_y="auto",
                ),
                rx.divider(width="100%"),
                rx.vstack(
                    rx.hstack(
                        rx.text("Subtotal", size="2", color_scheme="gray"),
                        rx.text(ShopState.cart_subtotal_fmt, size="2", weight="medium"),
                        justify="between",
                        width="100%",
                    ),
                    rx.hstack(
                        rx.text("Estimated Tax (8%)", size="2", color_scheme="gray"),
                        rx.text(ShopState.cart_tax_fmt, size="2", weight="medium"),
                        justify="between",
                        width="100%",
                    ),
                    rx.hstack(
                        rx.text("Total", size="3", weight="bold"),
                        rx.text(
                            ShopState.cart_total_fmt,
                            size="4",
                            weight="bold",
                            color="#dc2626",
                        ),
                        justify="between",
                        width="100%",
                    ),
                    spacing="2",
                    width="100%",
                ),
                rx.button(
                    rx.cond(
                        ShopState.is_checking_out,
                        rx.spinner(size="1"),
                        rx.icon("credit-card", size=16),
                    ),
                    "Complete Checkout",
                    size="3",
                    width="100%",
                    color_scheme="red",
                    disabled=ShopState.is_checking_out,
                    on_click=ShopState.checkout,
                    cursor="pointer",
                ),
                spacing="3",
                width="100%",
            ),
            rx.center(
                rx.vstack(
                    rx.icon("shopping-bag", size=34, color="#f87171"),
                    rx.text("Your cart is empty", size="3", weight="medium"),
                    rx.text(
                        "Add items from the storefront to start an order.",
                        size="2",
                        color_scheme="gray",
                        text_align="center",
                    ),
                    spacing="2",
                    align="center",
                    padding_y="2rem",
                ),
                width="100%",
            ),
        ),
        spacing="3",
        width="100%",
    )


def desktop_cart_sidebar() -> rx.Component:
    """Sticky cart card shown on desktop viewports."""
    return rx.card(
        cart_content(),
        width="100%",
        padding="1.25rem",
        position="sticky",
        top="84px",
        background="white",
        border="1px solid #fecaca",
    )


def mobile_cart_drawer() -> rx.Component:
    """Slide-over drawer for shopping cart on tablet/mobile viewports."""
    return rx.drawer.root(
        rx.drawer.overlay(z_index="50"),
        rx.drawer.portal(
            rx.drawer.content(
                rx.vstack(
                    rx.hstack(
                        rx.spacer(),
                        rx.icon_button(
                            rx.icon("x", size=16),
                            variant="ghost",
                            color_scheme="red",
                            on_click=lambda: ShopState.toggle_cart_drawer(False),
                            cursor="pointer",
                        ),
                        width="100%",
                    ),
                    cart_content(),
                    spacing="2",
                    width="100%",
                ),
                top="0",
                right="0",
                height="100vh",
                width="min(380px, 92vw)",
                padding="1.25rem",
                background="#fff5f5",
                z_index="60",
            )
        ),
        open=ShopState.cart_drawer_open,
        on_open_change=ShopState.toggle_cart_drawer,
        direction="right",
    )


def checkout_confirmation_modal() -> rx.Component:
    """Order confirmation dialog shown after a successful checkout."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.vstack(
                rx.center(
                    rx.icon("clock", size=34, color="#d97706"),
                    width="64px",
                    height="64px",
                    border_radius="999px",
                    background="#fef3c7",
                ),
                rx.dialog.title("Order Placed!"),
                rx.dialog.description(
                    "Your order has been submitted as Pending and inventory stock was updated immediately. You can track Admin confirmation live in My Orders.",
                    text_align="center",
                    size="2",
                ),
                rx.card(
                    rx.vstack(
                        rx.hstack(
                            rx.text("Order Code", size="2", color_scheme="gray"),
                            rx.badge(
                                ShopState.last_order_code,
                                color_scheme="red",
                                variant="soft",
                            ),
                            justify="between",
                            width="100%",
                        ),
                        rx.hstack(
                            rx.text("Order Status", size="2", color_scheme="gray"),
                            rx.badge(
                                rx.icon("clock", size=12),
                                "Pending Confirmation",
                                color_scheme="amber",
                                variant="soft",
                                radius="full",
                            ),
                            justify="between",
                            width="100%",
                        ),
                        rx.hstack(
                            rx.text("Units Purchased", size="2", color_scheme="gray"),
                            rx.text(
                                ShopState.last_order_items_count,
                                size="2",
                                weight="bold",
                            ),
                            justify="between",
                            width="100%",
                        ),
                        rx.hstack(
                            rx.text("Total Charged", size="2", color_scheme="gray"),
                            rx.text(
                                ShopState.last_order_total,
                                size="3",
                                weight="bold",
                                color="#dc2626",
                            ),
                            justify="between",
                            width="100%",
                        ),
                        spacing="2",
                        width="100%",
                    ),
                    width="100%",
                    padding="0.9rem",
                    background="#fff5f5",
                    border="1px solid #fecaca",
                ),
                rx.button(
                    "Continue Shopping",
                    width="100%",
                    color_scheme="red",
                    on_click=ShopState.close_checkout_modal,
                    cursor="pointer",
                ),
                spacing="4",
                align="center",
                width="100%",
            ),
            max_width="420px",
            width="92vw",
        ),
        open=ShopState.checkout_modal_open,
    )
