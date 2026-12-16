"""Root redirect page (/)."""

from __future__ import annotations

import reflex as rx


def index_page() -> rx.Component:
    """Brief loading view while guard_index routes the user by role."""
    return rx.center(
        rx.vstack(
            rx.spinner(size="3", color_scheme="red"),
            rx.text("Redirecting to TechVault...", size="2", color_scheme="gray"),
            spacing="3",
            align="center",
        ),
        min_height="100vh",
        width="100%",
        background="linear-gradient(180deg, #fff5f5 0%, #fef2f2 50%, #ffffff 100%)",
    )
