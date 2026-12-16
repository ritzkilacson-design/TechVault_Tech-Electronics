"""Responsive navigation bars for Admin and Customer portals (Light Red Theme)."""

from __future__ import annotations

import reflex as rx

from techvault.components.badges import role_badge
from techvault.states.admin_state import AdminState
from techvault.states.base import BaseState
from techvault.states.shop_state import ShopState


def _brand_logo(subtitle: str) -> rx.Component:
    return rx.hstack(
        rx.center(
            rx.icon("cpu", size=20, color="white"),
            width="36px",
            height="36px",
            border_radius="10px",
            background="linear-gradient(135deg, #f87171 0%, #dc2626 100%)",
            box_shadow="0 4px 12px -2px rgba(239, 68, 68, 0.35)",
            flex_shrink="0",
        ),
        rx.vstack(
            rx.text("TechVault", weight="bold", size="4", line_height="1.1"),
            rx.text(subtitle, size="1", color_scheme="red", line_height="1.1"),
            spacing="0",
            align="start",
        ),
        spacing="3",
        align="center",
    )


def admin_navbar() -> rx.Component:
    """Top navigation bar for the Admin Dashboard."""
    return rx.box(
        rx.flex(
            _brand_logo("Admin Inventory & Ops"),
            rx.flex(
                rx.tooltip(
                    rx.button(
                        rx.cond(
                            AdminState.live_sync_enabled,
                            rx.icon("radio", size=14),
                            rx.icon("pause", size=14),
                        ),
                        rx.text(
                            rx.cond(
                                AdminState.live_sync_enabled,
                                "Live Sync",
                                "Sync Paused",
                            ),
                            display=rx.breakpoints(initial="none", sm="inline"),
                        ),
                        size="2",
                        variant="soft",
                        color_scheme=rx.cond(
                            AdminState.live_sync_enabled, "green", "gray"
                        ),
                        on_click=AdminState.toggle_live_sync,
                        cursor="pointer",
                    ),
                    content="Toggle 2s background real-time sync with customer checkouts",
                ),
                rx.hstack(
                    role_badge(BaseState.auth_role),
                    rx.text(
                        BaseState.display_name,
                        size="2",
                        weight="medium",
                        display=rx.breakpoints(initial="none", md="inline"),
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.button(
                    rx.icon("log-out", size=15),
                    rx.text(
                        "Logout",
                        display=rx.breakpoints(initial="none", sm="inline"),
                    ),
                    size="2",
                    variant="outline",
                    color_scheme="red",
                    on_click=BaseState.logout,
                    cursor="pointer",
                ),
                spacing="3",
                align="center",
                wrap="wrap",
            ),
            justify="between",
            align="center",
            width="100%",
            max_width="1400px",
            margin="0 auto",
            padding_x=rx.breakpoints(initial="1rem", md="2rem"),
            padding_y="0.85rem",
            gap="3",
            wrap="wrap",
        ),
        width="100%",
        border_bottom="1px solid #fecaca",
        background="rgba(255, 245, 245, 0.92)",
        position="sticky",
        top="0",
        z_index="40",
        backdrop_filter="blur(10px)",
    )


def shop_navbar() -> rx.Component:
    """Top navigation bar for the Customer Storefront."""
    return rx.box(
        rx.flex(
            _brand_logo("Tech & Electronics Store"),
            rx.flex(
                rx.segmented_control.root(
                    rx.segmented_control.item("Store", value="store"),
                    rx.segmented_control.item("My Orders", value="orders"),
                    value=ShopState.active_tab,
                    on_change=ShopState.set_active_tab,
                    size="2",
                ),
                rx.button(
                    rx.icon("shopping-cart", size=16),
                    rx.text("Cart", display=rx.breakpoints(initial="none", sm="inline")),
                    rx.cond(
                        ShopState.cart_item_count > 0,
                        rx.badge(
                            ShopState.cart_item_count,
                            color_scheme="red",
                            variant="solid",
                            radius="full",
                            size="1",
                        ),
                    ),
                    size="2",
                    variant="soft",
                    color_scheme="red",
                    on_click=lambda: ShopState.toggle_cart_drawer(True),
                    cursor="pointer",
                    display=rx.breakpoints(initial="flex", lg="none"),
                ),
                rx.hstack(
                    role_badge(BaseState.auth_role),
                    rx.text(
                        BaseState.display_name,
                        size="2",
                        weight="medium",
                        display=rx.breakpoints(initial="none", md="inline"),
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.button(
                    rx.icon("log-out", size=15),
                    rx.text(
                        "Logout",
                        display=rx.breakpoints(initial="none", sm="inline"),
                    ),
                    size="2",
                    variant="outline",
                    color_scheme="red",
                    on_click=BaseState.logout,
                    cursor="pointer",
                ),
                spacing="3",
                align="center",
                wrap="wrap",
            ),
            justify="between",
            align="center",
            width="100%",
            max_width="1400px",
            margin="0 auto",
            padding_x=rx.breakpoints(initial="1rem", md="2rem"),
            padding_y="0.85rem",
            gap="3",
            wrap="wrap",
        ),
        width="100%",
        border_bottom="1px solid #fecaca",
        background="rgba(255, 245, 245, 0.92)",
        position="sticky",
        top="0",
        z_index="40",
        backdrop_filter="blur(10px)",
    )
