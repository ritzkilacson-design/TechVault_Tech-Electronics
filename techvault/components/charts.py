"""Reactive rx.recharts analytics visualizations and async health probe card."""

from __future__ import annotations

import reflex as rx

from techvault.states.admin_state import AdminState


def stock_levels_bar_chart() -> rx.Component:
    """Live BarChart comparing current stock vs low-stock threshold per product."""
    return rx.card(
        rx.vstack(
            rx.hstack(
                rx.vstack(
                    rx.heading("Live Inventory Stock Levels", size="4"),
                    rx.text(
                        "Real-time stock units compared against low-stock thresholds",
                        size="2",
                        color_scheme="gray",
                    ),
                    spacing="1",
                    align="start",
                ),
                rx.badge("Live Recharts", color_scheme="red", variant="soft"),
                justify="between",
                align="center",
                width="100%",
                wrap="wrap",
                gap="2",
            ),
            rx.box(
                rx.recharts.bar_chart(
                    rx.recharts.cartesian_grid(stroke_dasharray="3 3", opacity=0.3),
                    rx.recharts.x_axis(data_key="name", font_size=11),
                    rx.recharts.y_axis(font_size=11),
                    rx.recharts.graphing_tooltip(),
                    rx.recharts.legend(),
                    rx.recharts.bar(
                        data_key="stock",
                        name="Current Stock",
                        fill="#ef4444",
                        radius=[6, 6, 0, 0],
                    ),
                    rx.recharts.bar(
                        data_key="threshold",
                        name="Low Threshold",
                        fill="#fca5a5",
                        radius=[6, 6, 0, 0],
                    ),
                    data=AdminState.stock_chart_data,
                    width="100%",
                    height=280,
                ),
                width="100%",
                min_height="280px",
            ),
            spacing="4",
            width="100%",
        ),
        width="100%",
        padding="1.25rem",
        background="white",
        border="1px solid #fecaca",
    )


def revenue_trend_area_chart() -> rx.Component:
    """Live AreaChart tracking order revenue across incoming checkouts."""
    return rx.card(
        rx.vstack(
            rx.hstack(
                rx.vstack(
                    rx.heading("Order Revenue Stream", size="4"),
                    rx.text(
                        "Updates automatically as customers complete checkout",
                        size="2",
                        color_scheme="gray",
                    ),
                    spacing="1",
                    align="start",
                ),
                rx.badge(
                    AdminState.total_revenue,
                    color_scheme="red",
                    variant="soft",
                    size="2",
                ),
                justify="between",
                align="center",
                width="100%",
                wrap="wrap",
                gap="2",
            ),
            rx.box(
                rx.recharts.area_chart(
                    rx.recharts.cartesian_grid(stroke_dasharray="3 3", opacity=0.3),
                    rx.recharts.x_axis(data_key="order", font_size=11),
                    rx.recharts.y_axis(font_size=11),
                    rx.recharts.graphing_tooltip(),
                    rx.recharts.area(
                        data_key="revenue",
                        name="Order Total (₱)",
                        stroke="#e11d48",
                        fill="#fda4af",
                        fill_opacity=0.45,
                        type_="monotone",
                    ),
                    data=AdminState.revenue_chart_data,
                    width="100%",
                    height=260,
                ),
                width="100%",
                min_height="260px",
            ),
            spacing="4",
            width="100%",
        ),
        width="100%",
        padding="1.25rem",
        background="white",
        border="1px solid #fecaca",
    )


def category_distribution_pie_chart() -> rx.Component:
    """Live PieChart showing active inventory distribution by category."""
    return rx.card(
        rx.vstack(
            rx.vstack(
                rx.heading("Units by Category", size="4"),
                rx.text(
                    "Active stock distribution across product categories",
                    size="2",
                    color_scheme="gray",
                ),
                spacing="1",
                align="start",
            ),
            rx.box(
                rx.recharts.pie_chart(
                    rx.recharts.pie(
                        data=AdminState.category_chart_data,
                        data_key="value",
                        name_key="name",
                        cx="50%",
                        cy="50%",
                        inner_radius="45%",
                        outer_radius="78%",
                        padding_angle=3,
                        label=True,
                    ),
                    rx.recharts.graphing_tooltip(),
                    rx.recharts.legend(),
                    width="100%",
                    height=260,
                ),
                width="100%",
                min_height="260px",
            ),
            spacing="4",
            width="100%",
        ),
        width="100%",
        padding="1.25rem",
        background="white",
        border="1px solid #fecaca",
    )


def system_health_card() -> rx.Component:
    """Async httpx health probe & real-time background sync telemetry card."""
    return rx.card(
        rx.flex(
            rx.vstack(
                rx.hstack(
                    rx.icon("activity", size=18, color="#dc2626"),
                    rx.heading("System Observability & Live Sync", size="4"),
                    spacing="2",
                    align="center",
                ),
                rx.flex(
                    rx.badge(
                        "Sync: ",
                        AdminState.last_synced_at,
                        color_scheme="green",
                        variant="soft",
                    ),
                    rx.badge(
                        "Health: ",
                        AdminState.health_status,
                        color_scheme=rx.cond(
                            AdminState.health_error != "", "red", "crimson"
                        ),
                        variant="soft",
                    ),
                    rx.cond(
                        AdminState.health_latency_ms > 0,
                        rx.badge(
                            f"{AdminState.health_latency_ms} ms",
                            color_scheme="gray",
                            variant="outline",
                        ),
                    ),
                    gap="2",
                    wrap="wrap",
                ),
                rx.cond(
                    AdminState.health_error != "",
                    rx.text(AdminState.health_error, size="1", color_scheme="red"),
                ),
                rx.cond(
                    AdminState.sync_error != "",
                    rx.text(AdminState.sync_error, size="1", color_scheme="red"),
                ),
                spacing="2",
                align="start",
            ),
            rx.button(
                rx.cond(
                    AdminState.health_checking,
                    rx.spinner(size="1"),
                    rx.icon("refresh-cw", size=14),
                ),
                "Probe /api/health",
                size="2",
                variant="soft",
                color_scheme="red",
                disabled=AdminState.health_checking,
                on_click=AdminState.check_system_health,
                cursor="pointer",
            ),
            justify="between",
            align="center",
            width="100%",
            gap="3",
            wrap="wrap",
        ),
        width="100%",
        padding="1.15rem",
        background="white",
        border="1px solid #fecaca",
    )
