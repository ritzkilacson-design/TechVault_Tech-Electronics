"""Structured logging configuration and FastAPI health-check hook."""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone
from typing import Any

from sqlmodel import select


def configure_logging() -> logging.Logger:
    """Configure structured application logging."""
    level_name = os.getenv("LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    logger = logging.getLogger("techvault")
    logger.setLevel(level)
    return logger


logger = configure_logging()


def register_health_endpoint(app: Any) -> None:
    """Attach a lightweight /api/health endpoint for Docker/load-balancer probes."""
    from starlette.responses import JSONResponse

    api = getattr(app, "api", None) or getattr(app, "_api", None)
    if api is None:
        return

    async def health_check(_request: Any = None) -> JSONResponse:
        from techvault.models import Product, get_session

        db_ok = True
        product_count = 0
        try:
            with get_session() as session:
                product_count = len(session.exec(select(Product)).all())
        except Exception as exc:  # pragma: no cover
            logger.error("Health check DB probe failed: %s", exc)
            db_ok = False

        status = "healthy" if db_ok else "degraded"
        return JSONResponse(
            {
                "status": status,
                "service": "techvault-reflex",
                "environment": os.getenv("APP_ENV", "development"),
                "database": "connected" if db_ok else "error",
                "products_tracked": product_count,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    if hasattr(api, "add_route"):
        api.add_route("/api/health", health_check, methods=["GET"])
    elif hasattr(api, "get"):
        api.get("/api/health")(health_check)
