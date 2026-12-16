"""Authentication, registration, session token issuance, and route guards."""

from __future__ import annotations

import reflex as rx
from sqlmodel import select

from techvault.logging_config import logger
from techvault.models import (
    SessionRecord,
    UserAccount,
    generate_session_token,
    get_session,
    hash_password,
    init_db,
    verify_password,
)
from techvault.states.base import BaseState


class AuthState(BaseState):
    """Handles dual-role login, account registration, and strict route guards."""

    # Login form inputs
    login_username: str = ""
    login_password: str = ""
    login_role_tab: str = "user"  # "user" | "admin"

    # Registration form inputs
    is_register_mode: bool = False
    reg_username: str = ""
    reg_full_name: str = ""
    reg_email: str = ""
    reg_password: str = ""
    reg_confirm_password: str = ""
    reg_role: str = "user"

    auth_error: str = ""
    auth_loading: bool = False

    # ------------------------------------------------------------------
    # Form Helpers
    # ------------------------------------------------------------------

    @rx.event
    def set_login_username(self, value: str) -> None:
        self.login_username = value

    @rx.event
    def set_login_password(self, value: str) -> None:
        self.login_password = value

    @rx.event
    def set_reg_username(self, value: str) -> None:
        self.reg_username = value

    @rx.event
    def set_reg_full_name(self, value: str) -> None:
        self.reg_full_name = value

    @rx.event
    def set_reg_email(self, value: str) -> None:
        self.reg_email = value

    @rx.event
    def set_reg_password(self, value: str) -> None:
        self.reg_password = value

    @rx.event
    def set_reg_confirm_password(self, value: str) -> None:
        self.reg_confirm_password = value

    @rx.event
    def set_reg_role(self, value: str) -> None:
        self.reg_role = value

    @rx.event
    def set_login_role_tab(self, role: str | list[str]) -> None:
        val = role[0] if isinstance(role, list) and role else str(role)
        self.login_role_tab = val if val in ("user", "admin") else "user"
        self.auth_error = ""

    @rx.event
    def toggle_register_mode(self) -> None:
        self.is_register_mode = not self.is_register_mode
        self.auth_error = ""

    def _issue_session(self, user: UserAccount) -> str:
        """Create a persisted SessionRecord and bind it to this tab's state."""
        token = generate_session_token()
        with get_session() as session:
            record = SessionRecord(
                token=token,
                user_id=user.id or 0,
                username=user.username,
                full_name=user.full_name or user.username,
                role=user.role,
            )
            session.add(record)
            session.commit()

        self.session_token = token
        self.auth_user_id = user.id or 0
        self.auth_username = user.username
        self.auth_full_name = user.full_name or user.username
        self.auth_role = user.role
        self.auth_checked = True
        return token

    # ------------------------------------------------------------------
    # Login & Registration Handlers
    # ------------------------------------------------------------------

    @rx.event
    def handle_login(self):
        """Authenticate credentials against SQLite and route by role."""
        init_db()
        self.auth_error = ""
        username = self.login_username.strip().lower()
        password = self.login_password

        if not username or not password:
            self.auth_error = "Please enter both username and password."
            return

        with get_session() as session:
            user = session.exec(
                select(UserAccount).where(UserAccount.username == username)
            ).first()

        if user is None or not verify_password(password, user.password_hash):
            self.auth_error = "Invalid username or password."
            return

        # Enforce dual-role portal separation on login
        if user.role != self.login_role_tab:
            expected_label = "Admin" if user.role == "admin" else "Customer"
            self.auth_error = (
                f"This account is registered as {expected_label}. "
                f"Switch to the {expected_label} login tab."
            )
            return

        self._issue_session(user)
        self.login_password = ""
        logger.info("Authenticated %s user '%s'.", user.role, user.username)

        target = "/admin" if user.role == "admin" else "/shop"
        return [
            rx.toast.success(f"Welcome back, {self.display_name}!"),
            rx.redirect(target),
        ]

    @rx.event
    def handle_register(self):
        """Register a new Customer or Admin account and sign in immediately."""
        init_db()
        self.auth_error = ""

        username = self.reg_username.strip().lower()
        full_name = self.reg_full_name.strip()
        email = self.reg_email.strip()
        password = self.reg_password
        confirm = self.reg_confirm_password
        role = self.reg_role if self.reg_role in ("user", "admin") else "user"

        if len(username) < 3:
            self.auth_error = "Username must be at least 3 characters."
            return
        if len(password) < 6:
            self.auth_error = "Password must be at least 6 characters."
            return
        if password != confirm:
            self.auth_error = "Passwords do not match."
            return

        with get_session() as session:
            existing = session.exec(
                select(UserAccount).where(UserAccount.username == username)
            ).first()
            if existing is not None:
                self.auth_error = f"Username '{username}' is already taken."
                return

            new_user = UserAccount(
                username=username,
                full_name=full_name or username.title(),
                email=email,
                password_hash=hash_password(password),
                role=role,
            )
            session.add(new_user)
            session.commit()
            session.refresh(new_user)

        self._issue_session(new_user)
        self.reg_password = ""
        self.reg_confirm_password = ""
        self.is_register_mode = False
        logger.info("Registered new %s account '%s'.", role, username)

        target = "/admin" if role == "admin" else "/shop"
        return [
            rx.toast.success(f"Account created! Signed in as {self.display_name}."),
            rx.redirect(target),
        ]

    # ------------------------------------------------------------------
    # Strict Route Guards
    # ------------------------------------------------------------------

    @rx.event
    def guard_index(self):
        """Redirect root path / to the appropriate portal or /login."""
        if self._verify_session_token():
            return rx.redirect("/admin" if self.auth_role == "admin" else "/shop")
        return rx.redirect("/login")

    @rx.event
    def guard_login(self):
        """Redirect already-authenticated users away from /login."""
        if self._verify_session_token():
            return rx.redirect("/admin" if self.auth_role == "admin" else "/shop")

    @rx.event
    def guard_admin(self):
        """Strict route guard for /admin — blocks guests and regular Users."""
        if not self._verify_session_token():
            return [
                rx.toast.warning("Please sign in to access the Admin dashboard."),
                rx.redirect("/login"),
            ]
        if self.auth_role != "admin":
            return [
                rx.toast.error("Access denied: Admin privileges required."),
                rx.redirect("/shop"),
            ]

    @rx.event
    def guard_shop(self):
        """Strict route guard for /shop — directs guests to /login and Admins to /admin."""
        if not self._verify_session_token():
            return [
                rx.toast.warning("Please sign in to browse the storefront."),
                rx.redirect("/login"),
            ]
        if self.auth_role == "admin":
            return [
                rx.toast.info("Redirected to Admin Management Dashboard."),
                rx.redirect("/admin"),
            ]
