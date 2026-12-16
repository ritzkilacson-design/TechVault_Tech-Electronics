# TechVault — Python Reflex Inventory & Shopping Cart Web App

A full-stack, multi-role **Inventory Management & Storefront Checkout** web application built with **Python Reflex**, **SQLModel (SQLite)**, **Recharts**, and **Docker / Reflex Cloud** deployment support.

## Key Features

- **Dual-Role Authentication & Route Guards**:
  - Salted PBKDF2-HMAC-SHA256 password hashing stored in SQLite (`UserAccount`).
  - Cryptographic per-tab session tokens (`SessionRecord` + `rx.SessionStorage`) so **Admin** and **Customer** sessions can run **side-by-side in two tabs of the same browser**.
  - Strict server-side `on_load` route guards (`/admin`, `/shop`, `/login`, `/`) plus conditional UI gating so restricted elements never flash for unauthorized users.
- **Admin Inventory Management (CRUD + Stock Tagging)**:
  - Create, Read, Update, Archive/Restore, and Permanently Delete products.
  - Inline `+1` / `-1` stock restock controls.
  - Dynamic stock badges (**In Stock**, **Low Stock**, **Overstock**, **Out of Stock**) based on configurable thresholds, plus manual tag overrides.
- **Customer Storefront, Cart & Atomic Checkout**:
  - Browse all active (non-archived) inventory with debounced search and category filters.
  - Responsive shopping cart (sticky sidebar on desktop, slide-over drawer on mobile/tablet).
  - Strict stock validation preventing cart quantities above available inventory, re-verified against live SQLite stock at checkout.
- **Real-Time Admin Sync & Live Analytics**:
  - Non-blocking `@rx.event(background=True)` live-sync loop with `async with self:` locking updates Admin stock counts, order logs, and charts automatically when a customer checks out — **no manual page refresh required**.
  - Reactive `rx.recharts` visualizations: **Inventory Stock vs. Threshold BarChart**, **Order Revenue AreaChart**, and **Category Distribution PieChart**.
  - Async `httpx` probe against `/api/health` with loading and error guards.
- **State Optimization**:
  - Modular substates (`BaseState`, `AuthState`, `AdminState`, `ShopState`), backend-only variables (`_sync_loop_running`, `_last_fingerprint`), cached computed vars (`@rx.var(cache=True)`), and 300ms debounced search inputs (`rx.debounce_input`).

---

## Quick Start (Local Development)

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the Reflex app
reflex run
```

Open `http://localhost:3000` in your browser.

### Creating Accounts (Side-by-Side Ready)

Use the **Create Account** link on `/login` to register your own **Admin** and **Customer** accounts (stored in SQLite with salted PBKDF2 password hashing).

> **Side-by-Side Demo Tip**: Open `/login` in **Tab 1** and sign in with your **Admin** account, then open `/login` in **Tab 2** and sign in with your **Customer** account. Place an order in Tab 2 and watch Tab 1's inventory table, pending orders, and charts update automatically in ~2 seconds!

---

## Project Structure

```text
├── rxconfig.py                 # Reflex configuration (SQLite + optional Redis)
├── requirements.txt            # Python dependencies
├── Dockerfile                  # Production container build + HEALTHCHECK
├── docker-compose.yml          # Production stack (Backend + Redis + Caddy)
├── Caddyfile                   # Reverse proxy & TLS configuration
├── DEPLOYMENT.md               # Reflex Cloud & Docker Compose guide
└── techvault/
    ├── techvault.py            # App entry point, theme, routes, /api/health
    ├── models.py               # SQLModel rx.Model tables, DTOs, seed data
    ├── logging_config.py       # Structured logging & /api/health hook
    ├── states/
    │   ├── base.py             # Lean BaseState + SessionStorage token verification
    │   ├── auth_state.py       # Dual-role login, registration, route guards
    │   ├── admin_state.py      # CRUD, stock tags, live sync, httpx probe, charts
    │   └── shop_state.py       # Storefront, cart, stock validation, checkout
    ├── components/
    │   ├── badges.py           # Stock status & role badges
    │   ├── navbar.py           # Responsive Admin & Customer navbars
    │   ├── admin_modals.py     # Add/Edit & Delete confirmation dialogs
    │   ├── charts.py           # Reactive rx.recharts & health card
    │   ├── product_cards.py    # Storefront product cards
    │   └── cart_panel.py       # Desktop cart sidebar, mobile drawer, receipt modal
    └── pages/
        ├── index.py            # / smart redirect
        ├── login.py            # /login dual-role auth & registration
        ├── admin.py            # /admin guarded inventory, orders & analytics
        └── shop.py             # /shop guarded storefront & order history
```

