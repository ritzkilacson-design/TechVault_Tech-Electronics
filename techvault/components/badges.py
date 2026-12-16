"""Visual status badges and image source helpers for TechVault."""

from __future__ import annotations

import reflex as rx


def resolve_image_src(image_url: rx.Var[str]) -> rx.Var[str]:
    """Resolve either an external URL/data URI or a Reflex uploaded filename."""
    return rx.cond(
        image_url.startswith("http")
        | image_url.startswith("data:")
        | image_url.startswith("/"),
        image_url,
        rx.get_upload_url(image_url),
    )


def stock_status_badge(status: rx.Var[str]) -> rx.Component:
    """Color-coded badge for Out of Stock, Low Stock, Overstock, and In Stock."""
    return rx.match(
        status,
        (
            "Out of Stock",
            rx.badge(
                rx.icon("circle-x", size=12),
                "Out of Stock",
                color_scheme="red",
                variant="solid",
                radius="full",
                size="2",
            ),
        ),
        (
            "Low Stock",
            rx.badge(
                rx.icon("triangle-alert", size=12),
                "Low Stock",
                color_scheme="amber",
                variant="soft",
                radius="full",
                size="2",
            ),
        ),
        (
            "Overstock",
            rx.badge(
                rx.icon("layers", size=12),
                "Overstock",
                color_scheme="crimson",
                variant="soft",
                radius="full",
                size="2",
            ),
        ),
        rx.badge(
            rx.icon("circle-check", size=12),
            "In Stock",
            color_scheme="green",
            variant="soft",
            radius="full",
            size="2",
        ),
    )


def order_status_badge(status: rx.Var[str]) -> rx.Component:
    """Color-coded badge for Pending, Confirmed, and Completed orders."""
    return rx.match(
        status,
        (
            "Pending",
            rx.badge(
                rx.icon("clock", size=12),
                "Pending",
                color_scheme="amber",
                variant="soft",
                radius="full",
                size="2",
            ),
        ),
        (
            "Confirmed",
            rx.badge(
                rx.icon("badge-check", size=12),
                "Confirmed",
                color_scheme="red",
                variant="soft",
                radius="full",
                size="2",
            ),
        ),
        rx.badge(
            rx.icon("circle-check", size=12),
            "Completed",
            color_scheme="green",
            variant="soft",
            radius="full",
            size="2",
        ),
    )


def role_badge(role: rx.Var[str]) -> rx.Component:
    """Display Admin or Customer role pill."""
    return rx.cond(
        role == "admin",
        rx.badge(
            rx.icon("shield-check", size=12),
            "Admin",
            color_scheme="red",
            variant="solid",
            radius="full",
        ),
        rx.badge(
            rx.icon("user", size=12),
            "Customer",
            color_scheme="crimson",
            variant="soft",
            radius="full",
        ),
    )
