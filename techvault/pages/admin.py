"""Admin Dashboard page (/admin) — Light Red Theme, Product Photos, & Order Workflow."""

from __future__ import annotations

import reflex as rx

from techvault.components.admin_modals import (
    delete_confirm_modal,
    product_form_modal,
)
from techvault.components.badges import (
    order_status_badge,
    resolve_image_src,
    stock_status_badge,
)
from techvault.components.charts import (
    category_distribution_pie_chart,
    revenue_trend_area_chart,
    stock_levels_bar_chart,
    system_health_card,
)
from techvault.components.navbar import admin_navbar
from techvault.models import OrderRecord, ProductItem
from techvault.states.admin_state import PRODUCT_CATEGORIES, AdminState
from techvault.states.base import BaseState


def _kpi_card(
    title: str,
    value: rx.Var,
    icon_name: str,
    color_scheme: str,
    subtitle: str,
) -> rx.Component:
    return rx.card(
        rx.hstack(
            rx.vstack(
                rx.text(title, size="2", color_scheme="gray", weight="medium"),
                rx.heading(value, size="6", weight="bold"),
                rx.text(subtitle, size="1", color_scheme="gray"),
                spacing="1",
                align="start",
            ),
            rx.center(
                rx.icon(icon_name, size=20),
                width="42px",
                height="42px",
                border_radius="10px",
                background=f"var(--{color_scheme}-a3)",
                color=f"var(--{color_scheme}-11)",
                flex_shrink="0",
            ),
            justify="between",
            align="center",
            width="100%",
        ),
        width="100%",
        padding="1rem",
        background="white",
        border="1px solid #fecaca",
    )


def _inventory_row(item: ProductItem) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.hstack(
                rx.cond(
                    item.image_url != "",
                    rx.image(
                        src=resolve_image_src(item.image_url),
                        width="44px",
                        height="44px",
                        object_fit="cover",
                        border_radius="8px",
                        border="1px solid #fecaca",
                        flex_shrink="0",
                    ),
                    rx.center(
                        rx.icon("image", size=18, color="#f87171"),
                        width="44px",
                        height="44px",
                        border_radius="8px",
                        background="#fff1f2",
                        border="1px dashed #fca5a5",
                        flex_shrink="0",
                    ),
                ),
                rx.vstack(
                    rx.text(item.name, weight="bold", size="2"),
                    rx.text(item.sku, size="1", color_scheme="gray"),
                    spacing="0",
                    align="start",
                ),
                spacing="3",
                align="center",
            )
        ),
        rx.table.cell(
            rx.badge(item.category, color_scheme="red", variant="soft", size="1")
        ),
        rx.table.cell(rx.text(f"₱{item.price:.2f}", weight="medium", size="2")),
        rx.table.cell(
            rx.hstack(
                rx.icon_button(
                    rx.icon("minus", size=12),
                    size="1",
                    variant="soft",
                    color_scheme="gray",
                    disabled=item.stock <= 0,
                    on_click=lambda: AdminState.adjust_stock(item.id, -1),
                    cursor="pointer",
                ),
                rx.text(
                    item.stock,
                    size="2",
                    weight="bold",
                    min_width="28px",
                    text_align="center",
                ),
                rx.icon_button(
                    rx.icon("plus", size=12),
                    size="1",
                    variant="soft",
                    color_scheme="red",
                    on_click=lambda: AdminState.adjust_stock(item.id, 1),
                    cursor="pointer",
                ),
                spacing="2",
                align="center",
            )
        ),
        rx.table.cell(stock_status_badge(item.computed_status)),
        rx.table.cell(
            rx.select(
                ["auto", "in_stock", "low_stock", "overstock"],
                value=item.status_override,
                on_change=lambda val: AdminState.update_status_override(item.id, val),
                size="1",
            )
        ),
        rx.table.cell(
            rx.hstack(
                rx.tooltip(
                    rx.icon_button(
                        rx.icon("pencil", size=14),
                        size="1",
                        variant="soft",
                        color_scheme="red",
                        on_click=lambda: AdminState.open_edit_modal(item.id),
                        cursor="pointer",
                    ),
                    content="Edit item & photo",
                ),
                rx.tooltip(
                    rx.icon_button(
                        rx.cond(
                            item.is_archived,
                            rx.icon("archive-restore", size=14),
                            rx.icon("archive", size=14),
                        ),
                        size="1",
                        variant="soft",
                        color_scheme=rx.cond(item.is_archived, "green", "amber"),
                        on_click=lambda: AdminState.toggle_archive_product(item.id),
                        cursor="pointer",
                    ),
                    content=rx.cond(
                        item.is_archived,
                        "Restore to Storefront",
                        "Archive (hide from Storefront)",
                    ),
                ),
                rx.tooltip(
                    rx.icon_button(
                        rx.icon("trash-2", size=14),
                        size="1",
                        variant="soft",
                        color_scheme="red",
                        on_click=lambda: AdminState.open_delete_modal(
                            item.id, item.name
                        ),
                        cursor="pointer",
                    ),
                    content="Delete permanently",
                ),
                spacing="2",
                align="center",
            )
        ),
        align="center",
    )


def _inventory_tab() -> rx.Component:
    return rx.vstack(
        rx.card(
            rx.flex(
                rx.box(
                    rx.debounce_input(
                        rx.input(
                            rx.input.slot(rx.icon("search", size=15)),
                            placeholder="Search by name, SKU, or description...",
                            value=AdminState.search_query,
                            on_change=AdminState.set_search_query,
                            width="100%",
                        ),
                        debounce_timeout=300,
                    ),
                    flex="1 1 240px",
                    min_width="200px",
                ),
                rx.select(
                    ["All", *PRODUCT_CATEGORIES],
                    value=AdminState.category_filter,
                    on_change=AdminState.set_category_filter,
                    size="2",
                ),
                rx.select(
                    ["All", "In Stock", "Low Stock", "Overstock", "Out of Stock"],
                    value=AdminState.status_filter,
                    on_change=AdminState.set_status_filter,
                    size="2",
                ),
                rx.hstack(
                    rx.switch(
                        checked=AdminState.show_archived,
                        on_change=AdminState.toggle_show_archived,
                        color_scheme="red",
                    ),
                    rx.text(
                        f"Archived ({AdminState.archived_product_count})",
                        size="2",
                        weight="medium",
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.button(
                    rx.icon("plus", size=16),
                    "Add Product",
                    color_scheme="red",
                    size="2",
                    on_click=AdminState.open_add_modal,
                    cursor="pointer",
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
        rx.card(
            rx.box(
                rx.cond(
                    AdminState.filtered_products.length() > 0,
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                rx.table.column_header_cell("Product / Photo"),
                                rx.table.column_header_cell("Category"),
                                rx.table.column_header_cell("Price"),
                                rx.table.column_header_cell("Stock"),
                                rx.table.column_header_cell("Status"),
                                rx.table.column_header_cell("Tag Mode"),
                                rx.table.column_header_cell("Actions"),
                            )
                        ),
                        rx.table.body(
                            rx.foreach(AdminState.filtered_products, _inventory_row)
                        ),
                        variant="surface",
                        size="2",
                        width="100%",
                    ),
                    rx.center(
                        rx.vstack(
                            rx.icon("package-open", size=34, color="#f87171"),
                            rx.text("No matching inventory items", weight="medium"),
                            rx.text(
                                "Adjust your filters or add a new product.",
                                size="2",
                                color_scheme="gray",
                            ),
                            spacing="2",
                            align="center",
                            padding_y="2.5rem",
                        ),
                        width="100%",
                    ),
                ),
                width="100%",
                overflow_x="auto",
            ),
            width="100%",
            padding="0.5rem",
            background="white",
            border="1px solid #fecaca",
        ),
        spacing="4",
        width="100%",
    )


def _order_row(order: OrderRecord) -> rx.Component:
    return rx.table.row(
        rx.table.cell(
            rx.badge(order.order_code, color_scheme="red", variant="soft")
        ),
        rx.table.cell(rx.text(order.username, weight="medium", size="2")),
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
        rx.table.cell(
            rx.hstack(
                # Quick action buttons based on current order state
                rx.cond(
                    order.status == "Pending",
                    rx.button(
                        rx.icon("badge-check", size=13),
                        "Confirm",
                        size="1",
                        color_scheme="red",
                        variant="solid",
                        on_click=lambda: AdminState.update_order_status(
                            order.id, "Confirmed"
                        ),
                        cursor="pointer",
                    ),
                ),
                rx.cond(
                    order.status != "Completed",
                    rx.button(
                        rx.icon("circle-check", size=13),
                        "Complete",
                        size="1",
                        color_scheme="green",
                        variant="soft",
                        on_click=lambda: AdminState.update_order_status(
                            order.id, "Completed"
                        ),
                        cursor="pointer",
                    ),
                ),
                # Full dropdown selector to switch between Pending / Confirmed / Completed anytime
                rx.select(
                    ["Pending", "Confirmed", "Completed"],
                    value=order.status,
                    on_change=lambda val: AdminState.update_order_status(order.id, val),
                    size="1",
                ),
                spacing="2",
                align="center",
            )
        ),
        rx.table.cell(rx.text(order.created_at, size="1", color_scheme="gray")),
        align="center",
    )


def _orders_tab() -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.flex(
                rx.vstack(
                    rx.heading("Customer Orders & Fulfillment", size="4"),
                    rx.text(
                        "Review incoming orders and confirm or mark them completed in real time.",
                        size="2",
                        color_scheme="gray",
                    ),
                    spacing="1",
                    align="start",
                ),
                rx.hstack(
                    rx.badge(
                        f"Pending: {AdminState.pending_orders_count}",
                        color_scheme="amber",
                        variant="soft",
                    ),
                    rx.badge(
                        f"Confirmed: {AdminState.confirmed_orders_count}",
                        color_scheme="red",
                        variant="soft",
                    ),
                    rx.badge(
                        f"Completed: {AdminState.completed_orders_count}",
                        color_scheme="green",
                        variant="soft",
                    ),
                    rx.badge(
                        f"Sync: {AdminState.last_synced_at}",
                        color_scheme="gray",
                        variant="outline",
                    ),
                    spacing="2",
                    wrap="wrap",
                ),
                justify="between",
                align="center",
                width="100%",
                wrap="wrap",
                gap="3",
            ),
            # Filter orders by Pending / Confirmed / Completed
            rx.segmented_control.root(
                rx.segmented_control.item(
                    f"All ({AdminState.total_orders_count})", value="All"
                ),
                rx.segmented_control.item(
                    f"Pending ({AdminState.pending_orders_count})", value="Pending"
                ),
                rx.segmented_control.item(
                    f"Confirmed ({AdminState.confirmed_orders_count})",
                    value="Confirmed",
                ),
                rx.segmented_control.item(
                    f"Completed ({AdminState.completed_orders_count})",
                    value="Completed",
                ),
                value=AdminState.order_status_filter,
                on_change=AdminState.set_order_status_filter,
                size="2",
            ),
            rx.box(
                rx.cond(
                    AdminState.filtered_orders.length() > 0,
                    rx.table.root(
                        rx.table.header(
                            rx.table.row(
                                rx.table.column_header_cell("Order Code"),
                                rx.table.column_header_cell("Customer"),
                                rx.table.column_header_cell("Items Purchased"),
                                rx.table.column_header_cell("Units"),
                                rx.table.column_header_cell("Total"),
                                rx.table.column_header_cell("Status"),
                                rx.table.column_header_cell("Fulfillment Action"),
                                rx.table.column_header_cell("Timestamp"),
                            )
                        ),
                        rx.table.body(
                            rx.foreach(AdminState.filtered_orders, _order_row)
                        ),
                        variant="surface",
                        size="2",
                        width="100%",
                    ),
                    rx.center(
                        rx.text(
                            "No orders match the selected status filter.",
                            size="2",
                            color_scheme="gray",
                            padding_y="2rem",
                        ),
                        width="100%",
                    ),
                ),
                width="100%",
                overflow_x="auto",
            ),
            spacing="4",
            width="100%",
        ),
        width="100%",
        padding="1.25rem",
        background="white",
        border="1px solid #fecaca",
    )


def _analytics_tab() -> rx.Component:
    return rx.vstack(
        system_health_card(),
        stock_levels_bar_chart(),
        rx.grid(
            revenue_trend_area_chart(),
            category_distribution_pie_chart(),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )


def _admin_dashboard_content() -> rx.Component:
    return rx.box(
        admin_navbar(),
        rx.vstack(
            rx.grid(
                _kpi_card(
                    "Active SKUs",
                    AdminState.active_product_count,
                    "package",
                    "red",
                    "Visible in storefront",
                ),
                _kpi_card(
                    "Inventory Value",
                    AdminState.total_inventory_value,
                    "banknote",
                    "crimson",
                    "Total active stock valuation",
                ),
                _kpi_card(
                    "Low / Out of Stock",
                    AdminState.low_stock_count,
                    "triangle-alert",
                    "amber",
                    "Needs restock attention",
                ),
                _kpi_card(
                    "Pending Orders",
                    AdminState.pending_orders_count,
                    "clock",
                    "amber",
                    f"{AdminState.confirmed_orders_count} confirmed · {AdminState.completed_orders_count} completed",
                ),
                _kpi_card(
                    "Total Revenue",
                    AdminState.total_revenue,
                    "trending-up",
                    "green",
                    f"{AdminState.total_orders_count} total orders",
                ),
                columns=rx.breakpoints(initial="1", sm="2", md="3", xl="5"),
                spacing="4",
                width="100%",
            ),
            rx.flex(
                rx.segmented_control.root(
                    rx.segmented_control.item("Inventory CRUD", value="inventory"),
                    rx.segmented_control.item(
                        f"Orders ({AdminState.pending_orders_count} pending)",
                        value="orders",
                    ),
                    rx.segmented_control.item("Live Analytics", value="analytics"),
                    value=AdminState.active_tab,
                    on_change=AdminState.set_active_tab,
                    size="2",
                ),
                rx.button(
                    rx.icon("refresh-cw", size=14),
                    "Refresh Now",
                    size="2",
                    variant="soft",
                    color_scheme="red",
                    on_click=AdminState.load_admin_data,
                    cursor="pointer",
                ),
                justify="between",
                align="center",
                width="100%",
                wrap="wrap",
                gap="3",
            ),
            rx.match(
                AdminState.active_tab,
                ("orders", _orders_tab()),
                ("analytics", _analytics_tab()),
                _inventory_tab(),
            ),
            spacing="5",
            width="100%",
            max_width="1400px",
            margin="0 auto",
            padding_x=rx.breakpoints(initial="1rem", md="2rem"),
            padding_y="1.5rem",
        ),
        product_form_modal(),
        delete_confirm_modal(),
        width="100%",
        min_height="100vh",
        overflow_x="hidden",
        background="linear-gradient(180deg, #fff5f5 0%, #fef2f2 45%, #ffffff 100%)",
    )


def admin_page() -> rx.Component:
    """Strictly protected Admin page — renders nothing restricted unless verified."""
    return rx.cond(
        BaseState.is_admin_authenticated,
        _admin_dashboard_content(),
        rx.center(
            rx.vstack(
                rx.spinner(size="3", color_scheme="red"),
                rx.text("Verifying Admin session...", size="2", color_scheme="gray"),
                spacing="3",
                align="center",
            ),
            min_height="100vh",
            width="100%",
            background="linear-gradient(180deg, #fff5f5 0%, #fef2f2 50%, #ffffff 100%)",
        ),
    )
