"""TechVault Reflex Application Entry Point."""

from __future__ import annotations

import reflex as rx

from techvault.logging_config import logger, register_health_endpoint
from techvault.models import init_db
from techvault.pages import admin_page, index_page, login_page, shop_page
from techvault.states.admin_state import AdminState
from techvault.states.auth_state import AuthState
from techvault.states.shop_state import ShopState

# Ensure SQLite tables and initial demo seed data exist on startup
init_db()
logger.info("TechVault application module initialized.")

app = rx.App()

# Attach /api/health endpoint for Docker / reverse-proxy health checks
register_health_endpoint(app)

# Register routes with strict server-side on_load guards & live-sync tasks
app.add_page(
    index_page,
    route="/",
    title="TechVault — Inventory & Storefront",
    on_load=AuthState.guard_index,
)

app.add_page(
    login_page,
    route="/login",
    title="Sign In | TechVault",
    on_load=AuthState.guard_login,
)

app.add_page(
    admin_page,
    route="/admin",
    title="Admin Dashboard | TechVault",
    on_load=[
        AuthState.guard_admin,
        AdminState.load_admin_data,
        AdminState.start_live_sync,
    ],
)

app.add_page(
    shop_page,
    route="/shop",
    title="Storefront | TechVault",
    on_load=[
        AuthState.guard_shop,
        ShopState.load_shop_data,
        ShopState.start_shop_sync,
    ],
)
