"""Lean BaseState holding session token and shared identity metadata.

Using rx.SessionStorage for the session token allows side-by-side Admin and
User sessions in separate browser tabs while still persisting across reloads
within each tab.
"""

from __future__ import annotations

from datetime import datetime, timezone

import reflex as rx
from sqlmodel import select

from techvault.logging_config import logger
from techvault.models import SessionRecord, get_session, init_db


class BaseState(rx.State):
    """Shared authentication identity substate base."""

    # Per-tab browser SessionStorage token verified against SQLite SessionRecord
    session_token: str = rx.SessionStorage("", name="techvault_session_token")

    auth_user_id: int = 0
    auth_username: str = ""
    auth_full_name: str = ""
    auth_role: str = ""  # "admin" | "user" | ""
    auth_checked: bool = False

    @rx.var(cache=True)
    def is_authenticated(self) -> bool:
        return self.auth_checked and self.auth_user_id > 0 and self.auth_role in ("admin", "user")

    @rx.var(cache=True)
    def is_admin_authenticated(self) -> bool:
        return self.auth_checked and self.auth_user_id > 0 and self.auth_role == "admin"

    @rx.var(cache=True)
    def is_user_authenticated(self) -> bool:
        return self.auth_checked and self.auth_user_id > 0 and self.auth_role == "user"

    @rx.var(cache=True)
    def display_name(self) -> str:
        return self.auth_full_name or self.auth_username or "Guest"

    def _clear_auth_fields(self) -> None:
        self.auth_user_id = 0
        self.auth_username = ""
        self.auth_full_name = ""
        self.auth_role = ""
        self.auth_checked = True

    def _verify_session_token(self) -> bool:
        """Validate session_token against the SessionRecord table."""
        init_db()
        token = (self.session_token or "").strip()
        if not token:
            self._clear_auth_fields()
            return False

        with get_session() as session:
            record = session.exec(
                select(SessionRecord).where(SessionRecord.token == token)
            ).first()
            if record is None:
                self.session_token = ""
                self._clear_auth_fields()
                return False

            # Check expiration
            try:
                expires = datetime.fromisoformat(record.expires_at)
                if expires.tzinfo is None:
                    expires = expires.replace(tzinfo=timezone.utc)
                if datetime.now(timezone.utc) > expires:
                    session.delete(record)
                    session.commit()
                    self.session_token = ""
                    self._clear_auth_fields()
                    return False
            except Exception:
                pass

            self.auth_user_id = record.user_id
            self.auth_username = record.username
            self.auth_full_name = record.full_name or record.username
            self.auth_role = record.role
            self.auth_checked = True
            return True

    @rx.event
    def logout(self):
        """Invalidate the active session token in DB and return to /login."""
        token = (self.session_token or "").strip()
        username = self.auth_username
        if token:
            try:
                init_db()
                with get_session() as session:
                    rec = session.exec(
                        select(SessionRecord).where(SessionRecord.token == token)
                    ).first()
                    if rec is not None:
                        session.delete(rec)
                        session.commit()
            except Exception as exc:
                logger.warning("Failed to remove session record on logout: %s", exc)

        self.session_token = ""
        self._clear_auth_fields()
        logger.info("User '%s' logged out.", username or "unknown")
        return [
            rx.toast.info("Signed out successfully."),
            rx.redirect("/login"),
        ]
