"""Dual-role Login & Registration page (/login) — Light Red Theme."""

from __future__ import annotations

import reflex as rx

from techvault.states.auth_state import AuthState


def _login_form() -> rx.Component:
    return rx.vstack(
        rx.segmented_control.root(
            rx.segmented_control.item("Customer Storefront", value="user"),
            rx.segmented_control.item("Admin Portal", value="admin"),
            value=AuthState.login_role_tab,
            on_change=AuthState.set_login_role_tab,
            width="100%",
            size="2",
        ),
        rx.vstack(
            rx.text("Username", size="2", weight="medium"),
            rx.input(
                placeholder="Enter username",
                value=AuthState.login_username,
                on_change=AuthState.set_login_username,
                width="100%",
                size="3",
            ),
            spacing="1",
            width="100%",
        ),
        rx.vstack(
            rx.text("Password", size="2", weight="medium"),
            rx.input(
                type="password",
                placeholder="Enter password",
                value=AuthState.login_password,
                on_change=AuthState.set_login_password,
                width="100%",
                size="3",
            ),
            spacing="1",
            width="100%",
        ),
        rx.button(
            rx.icon("log-in", size=16),
            rx.cond(
                AuthState.login_role_tab == "admin",
                "Sign In to Admin Dashboard",
                "Sign In to Storefront",
            ),
            size="3",
            width="100%",
            color_scheme="red",
            on_click=AuthState.handle_login,
            cursor="pointer",
        ),
        spacing="4",
        width="100%",
    )


def _register_form() -> rx.Component:
    return rx.vstack(
        rx.grid(
            rx.vstack(
                rx.text("Username *", size="2", weight="medium"),
                rx.input(
                    placeholder="e.g., alex_dev",
                    value=AuthState.reg_username,
                    on_change=AuthState.set_reg_username,
                    width="100%",
                ),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                rx.text("Account Role *", size="2", weight="medium"),
                rx.select(
                    ["user", "admin"],
                    value=AuthState.reg_role,
                    on_change=AuthState.set_reg_role,
                    width="100%",
                ),
                spacing="1",
                width="100%",
            ),
            columns=rx.breakpoints(initial="1", sm="2"),
            spacing="3",
            width="100%",
        ),
        rx.vstack(
            rx.text("Full Name", size="2", weight="medium"),
            rx.input(
                placeholder="Alex Rivera",
                value=AuthState.reg_full_name,
                on_change=AuthState.set_reg_full_name,
                width="100%",
            ),
            spacing="1",
            width="100%",
        ),
        rx.vstack(
            rx.text("Email", size="2", weight="medium"),
            rx.input(
                type="email",
                placeholder="alex@example.com",
                value=AuthState.reg_email,
                on_change=AuthState.set_reg_email,
                width="100%",
            ),
            spacing="1",
            width="100%",
        ),
        rx.grid(
            rx.vstack(
                rx.text("Password *", size="2", weight="medium"),
                rx.input(
                    type="password",
                    placeholder="Min 6 chars",
                    value=AuthState.reg_password,
                    on_change=AuthState.set_reg_password,
                    width="100%",
                ),
                spacing="1",
                width="100%",
            ),
            rx.vstack(
                rx.text("Confirm Password *", size="2", weight="medium"),
                rx.input(
                    type="password",
                    placeholder="Repeat password",
                    value=AuthState.reg_confirm_password,
                    on_change=AuthState.set_reg_confirm_password,
                    width="100%",
                ),
                spacing="1",
                width="100%",
            ),
            columns=rx.breakpoints(initial="1", sm="2"),
            spacing="3",
            width="100%",
        ),
        rx.button(
            rx.icon("user-plus", size=16),
            "Create Account",
            size="3",
            width="100%",
            color_scheme="red",
            on_click=AuthState.handle_register,
            cursor="pointer",
        ),
        spacing="3",
        width="100%",
    )


def login_page() -> rx.Component:
    """Responsive authentication page supporting Admin & User portals."""
    return rx.center(
        rx.card(
            rx.vstack(
                rx.vstack(
                    rx.center(
                        rx.icon("cpu", size=28, color="white"),
                        width="54px",
                        height="54px",
                        border_radius="14px",
                        background="linear-gradient(135deg, #f87171 0%, #dc2626 100%)",
                        box_shadow="0 10px 25px -5px rgba(239, 68, 68, 0.45)",
                    ),
                    rx.heading("TechVault", size="7", weight="bold", color="#991b1b"),
                    rx.text(
                        "Real-Time Inventory Management & Storefront System",
                        size="2",
                        color_scheme="gray",
                        text_align="center",
                    ),
                    spacing="2",
                    align="center",
                    width="100%",
                ),
                rx.cond(
                    AuthState.auth_error != "",
                    rx.callout(
                        AuthState.auth_error,
                        icon="triangle-alert",
                        color_scheme="red",
                        width="100%",
                        size="1",
                    ),
                ),
                rx.cond(
                    AuthState.is_register_mode,
                    _register_form(),
                    _login_form(),
                ),
                rx.hstack(
                    rx.text(
                        rx.cond(
                            AuthState.is_register_mode,
                            "Already have an account?",
                            "Need a new account?",
                        ),
                        size="2",
                        color_scheme="gray",
                    ),
                    rx.link(
                        rx.cond(
                            AuthState.is_register_mode,
                            "Back to Sign In",
                            "Create Account",
                        ),
                        size="2",
                        weight="medium",
                        color_scheme="red",
                        on_click=AuthState.toggle_register_mode,
                        cursor="pointer",
                    ),
                    spacing="2",
                    justify="center",
                    width="100%",
                    padding_top="0.25rem",
                ),
                spacing="5",
                width="100%",
            ),
            width="100%",
            max_width="480px",
            padding=rx.breakpoints(initial="1.5rem", sm="2rem"),
            background="white",
            border="1px solid #fecaca",
            box_shadow="0 20px 50px -15px rgba(220, 38, 38, 0.16)",
        ),
        width="100%",
        min_height="100vh",
        padding="1.5rem 1rem",
        overflow_x="hidden",
        background="linear-gradient(135deg, #fff5f5 0%, #fee2e2 50%, #fff1f2 100%)",
    )
