"""Database models (SQLModel / rx.Model), password hashing, and seed helpers."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from pydantic import BaseModel
from sqlalchemy import text
from sqlmodel import Field, Session, SQLModel, create_engine, select

from techvault.logging_config import logger


def _ensure_sqlite_parent_dir(db_url: str) -> None:
    """Ensure the parent directory exists for SQLite file URLs."""
    if not db_url.startswith("sqlite:///"):
        return
    raw_path = db_url[len("sqlite:///") :]
    if not raw_path or raw_path == ":memory:":
        return
    parent = Path(raw_path).parent
    if str(parent) not in ("", "."):
        parent.mkdir(parents=True, exist_ok=True)


_DB_URL = os.getenv("DATABASE_URL", "sqlite:///techvault.db")
_ensure_sqlite_parent_dir(_DB_URL)
_CONNECT_ARGS = {"check_same_thread": False} if _DB_URL.startswith("sqlite") else {}
engine = create_engine(_DB_URL, connect_args=_CONNECT_ARGS)


def get_session() -> Session:
    """Create a new SQLModel database session."""
    return Session(engine)


# ---------------------------------------------------------------------------
# Password & Session Token Utilities
# ---------------------------------------------------------------------------

def hash_password(password: str, salt: Optional[str] = None) -> str:
    """Hash a plaintext password with PBKDF2-HMAC-SHA256 and a random salt."""
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt_hex),
        120_000,
    )
    return f"{salt_hex}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash."""
    if "$" not in stored_hash:
        return False
    salt_hex, expected_hex = stored_hash.split("$", 1)
    candidate = hash_password(password, salt=salt_hex)
    return hmac.compare_digest(candidate, f"{salt_hex}${expected_hex}")


def generate_session_token() -> str:
    """Generate a cryptographically secure random session token."""
    return secrets.token_urlsafe(32)


def utc_now_str() -> str:
    """Return an ISO-8601 UTC timestamp string."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


# ---------------------------------------------------------------------------
# SQLModel Database Tables
# ---------------------------------------------------------------------------

class UserAccount(SQLModel, table=True):
    """Registered Admin or Customer account."""

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    email: str = Field(default="")
    full_name: str = Field(default="")
    password_hash: str
    role: str = Field(default="user", index=True)  # "admin" | "user"
    created_at: str = Field(default_factory=utc_now_str)


class SessionRecord(SQLModel, table=True):
    """Active server-side session token mapped to an authenticated account."""

    id: Optional[int] = Field(default=None, primary_key=True)
    token: str = Field(index=True, unique=True)
    user_id: int = Field(index=True)
    username: str
    full_name: str = Field(default="")
    role: str = Field(index=True)
    created_at: str = Field(default_factory=utc_now_str)
    expires_at: str = Field(
        default_factory=lambda: (
            datetime.now(timezone.utc) + timedelta(hours=24)
        ).isoformat()
    )


class Product(SQLModel, table=True):
    """Inventory product record."""

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    sku: str = Field(default="", index=True)
    category: str = Field(default="General", index=True)
    description: str = Field(default="")
    image_url: str = Field(default="")
    price: float = Field(default=0.0)
    stock: int = Field(default=0)
    low_stock_threshold: int = Field(default=8)
    overstock_threshold: int = Field(default=50)
    # "auto" | "low_stock" | "overstock" | "in_stock"
    status_override: str = Field(default="auto")
    is_archived: bool = Field(default=False, index=True)
    created_at: str = Field(default_factory=utc_now_str)
    updated_at: str = Field(default_factory=utc_now_str)


class Order(SQLModel, table=True):
    """Completed customer checkout order."""

    id: Optional[int] = Field(default=None, primary_key=True)
    order_code: str = Field(index=True, unique=True)
    user_id: int = Field(index=True)
    username: str
    total_amount: float = Field(default=0.0)
    item_count: int = Field(default=0)
    items_json: str = Field(default="[]")
    status: str = Field(default="Pending", index=True)  # "Pending" | "Confirmed" | "Completed"
    created_at: str = Field(default_factory=utc_now_str)


# ---------------------------------------------------------------------------
# Lightweight Pydantic DTOs for Reactive State (Lean WebSocket Payloads)
# ---------------------------------------------------------------------------

class ProductItem(BaseModel):
    """Serializable product view model for Reflex State."""

    id: int
    name: str
    sku: str
    category: str
    description: str
    image_url: str = ""
    price: float
    stock: int
    low_stock_threshold: int
    overstock_threshold: int
    status_override: str
    computed_status: str  # "Out of Stock" | "Low Stock" | "Overstock" | "In Stock"
    is_archived: bool
    updated_at: str


class CartItem(BaseModel):
    """Single line item inside the user's shopping cart."""

    product_id: int
    name: str
    sku: str
    category: str
    image_url: str = ""
    price: float
    quantity: int
    max_stock: int
    line_total: float


class OrderLineItem(BaseModel):
    """Single item recorded inside a finalized order."""

    product_id: int
    name: str
    sku: str
    price: float
    quantity: int
    subtotal: float


class OrderRecord(BaseModel):
    """Serializable order view model for Admin and Customer views."""

    id: int
    order_code: str
    username: str
    total_amount: float
    item_count: int
    items_summary: str
    status: str
    created_at: str


# ---------------------------------------------------------------------------
# Domain Helpers
# ---------------------------------------------------------------------------

def resolve_stock_status(
    stock: int,
    low_threshold: int,
    overstock_threshold: int,
    override: str = "auto",
) -> str:
    """Compute human-readable stock status honoring manual overrides."""
    if stock <= 0:
        return "Out of Stock"
    if override == "low_stock":
        return "Low Stock"
    if override == "overstock":
        return "Overstock"
    if override == "in_stock":
        return "In Stock"
    if stock <= low_threshold:
        return "Low Stock"
    if stock >= overstock_threshold:
        return "Overstock"
    return "In Stock"


def product_to_dto(p: Product) -> ProductItem:
    """Convert a SQLModel Product row to a lean ProductItem DTO."""
    return ProductItem(
        id=p.id or 0,
        name=p.name,
        sku=p.sku or f"TV-{(p.id or 0):04d}",
        category=p.category,
        description=p.description,
        image_url=p.image_url or "",
        price=round(float(p.price), 2),
        stock=int(p.stock),
        low_stock_threshold=int(p.low_stock_threshold),
        overstock_threshold=int(p.overstock_threshold),
        status_override=p.status_override or "auto",
        computed_status=resolve_stock_status(
            p.stock, p.low_stock_threshold, p.overstock_threshold, p.status_override
        ),
        is_archived=bool(p.is_archived),
        updated_at=p.updated_at or "",
    )


def order_to_dto(o: Order) -> OrderRecord:
    """Convert a SQLModel Order row to a lean OrderRecord DTO."""
    try:
        raw_items = json.loads(o.items_json or "[]")
        summary = ", ".join(
            f"{item.get('name', 'Item')} ×{item.get('quantity', 1)}"
            for item in raw_items
        )
    except Exception:
        summary = f"{o.item_count} item(s)"
    return OrderRecord(
        id=o.id or 0,
        order_code=o.order_code,
        username=o.username,
        total_amount=round(float(o.total_amount), 2),
        item_count=int(o.item_count),
        items_summary=summary or "No items",
        status=o.status,
        created_at=o.created_at,
    )


# ---------------------------------------------------------------------------
# Database Initialization & Seed Data
# ---------------------------------------------------------------------------

_DB_INITIALIZED = False


def init_db() -> None:
    """Create tables if needed and seed initial demo accounts, products, and orders."""
    global _DB_INITIALIZED
    if _DB_INITIALIZED:
        return

    SQLModel.metadata.create_all(engine)

    # Lightweight SQLite migration for adding image_url to existing databases
    if _DB_URL.startswith("sqlite"):
        with engine.begin() as conn:
            cols = [
                row[1] for row in conn.execute(text("PRAGMA table_info(product)")).all()
            ]
            if "image_url" not in cols:
                conn.execute(
                    text("ALTER TABLE product ADD COLUMN image_url VARCHAR DEFAULT ''")
                )
                logger.info("Migrated product table: added image_url column.")

    with get_session() as session:
        # Seed initial tech inventory (PHP Peso pricing) if empty
        existing_products = session.exec(select(Product)).all()
        if not existing_products:
            seed_products = [
                Product(
                    name="Keychron K8 Pro Mechanical Keyboard",
                    sku="TV-KB01",
                    category="Peripherals",
                    description="Wireless QMK/VIA hot-swappable aluminum mechanical keyboard with tactile brown switches.",
                    price=5995.00,
                    stock=24,
                    low_stock_threshold=8,
                    overstock_threshold=50,
                ),
                Product(
                    name="Sony WH-1000XM5 Wireless Headphones",
                    sku="TV-AU02",
                    category="Audio",
                    description="Industry-leading noise cancellation with 30-hour battery life and multipoint Bluetooth.",
                    price=19990.00,
                    stock=5,
                    low_stock_threshold=8,
                    overstock_threshold=40,
                ),
                Product(
                    name="Logitech MX Master 3S Mouse",
                    sku="TV-PR03",
                    category="Peripherals",
                    description="8000 DPI ergonomic wireless mouse with MagSpeed electromagnetic scroll wheel.",
                    price=5495.00,
                    stock=62,
                    low_stock_threshold=10,
                    overstock_threshold=50,
                ),
                Product(
                    name="LG UltraGear 27\" QHD 165Hz Monitor",
                    sku="TV-DP04",
                    category="Displays",
                    description="Nano IPS 1ms gaming and productivity monitor with HDR10 and adjustable stand.",
                    price=16950.00,
                    stock=6,
                    low_stock_threshold=8,
                    overstock_threshold=30,
                ),
                Product(
                    name="Anker 737 140W GaN Power Bank",
                    sku="TV-AC05",
                    category="Accessories",
                    description="24,000mAh smart digital display portable charger for laptops, tablets, and phones.",
                    price=6995.00,
                    stock=18,
                    low_stock_threshold=8,
                    overstock_threshold=45,
                ),
                Product(
                    name="Samsung 990 PRO 2TB NVMe SSD",
                    sku="TV-CP06",
                    category="Computing",
                    description="PCIe Gen4 x4 M.2 solid-state drive delivering up to 7,450 MB/s sequential read speeds.",
                    price=9495.00,
                    stock=31,
                    low_stock_threshold=10,
                    overstock_threshold=55,
                ),
                Product(
                    name="UGREEN Revodok Pro 10-in-1 USB-C Hub",
                    sku="TV-AC07",
                    category="Accessories",
                    description="Dual 4K HDMI, 100W Power Delivery, Gigabit Ethernet, and SD/TF card reader.",
                    price=2995.00,
                    stock=74,
                    low_stock_threshold=12,
                    overstock_threshold=50,
                ),
                Product(
                    name="Shure MV7+ Podcast Microphone",
                    sku="TV-AU08",
                    category="Audio",
                    description="Hybrid USB-C and XLR dynamic microphone with real-time denoiser and LED touch panel.",
                    price=15490.00,
                    stock=4,
                    low_stock_threshold=6,
                    overstock_threshold=25,
                ),
            ]
            for prod in seed_products:
                session.add(prod)
            session.commit()
            logger.info("Seeded %d initial products.", len(seed_products))

    _DB_INITIALIZED = True
