"""Admin modals for creating, editing (with photo upload), and deleting items."""

from __future__ import annotations

import reflex as rx

from techvault.components.badges import resolve_image_src
from techvault.states.admin_state import PRODUCT_CATEGORIES, AdminState


def _photo_upload_section() -> rx.Component:
    return rx.vstack(
        rx.hstack(
            rx.text("Product Photo", size="2", weight="medium"),
            rx.cond(
                AdminState.form_image_url != "",
                rx.button(
                    rx.icon("x", size=12),
                    "Remove Photo",
                    size="1",
                    variant="ghost",
                    color_scheme="red",
                    on_click=AdminState.clear_form_image,
                    cursor="pointer",
                ),
            ),
            justify="between",
            align="center",
            width="100%",
        ),
        rx.flex(
            # Live preview thumbnail
            rx.cond(
                AdminState.form_image_url != "",
                rx.image(
                    src=resolve_image_src(AdminState.form_image_url),
                    width="96px",
                    height="96px",
                    object_fit="cover",
                    border_radius="10px",
                    border="1px solid var(--red-a5)",
                    flex_shrink="0",
                ),
                rx.center(
                    rx.icon("image", size=26, color="var(--red-8)"),
                    width="96px",
                    height="96px",
                    border_radius="10px",
                    background="var(--red-a2)",
                    border="1px dashed var(--red-a6)",
                    flex_shrink="0",
                ),
            ),
            # Upload dropzone + URL input
            rx.vstack(
                rx.upload(
                    rx.hstack(
                        rx.cond(
                            AdminState.uploading_image,
                            rx.spinner(size="1", color_scheme="red"),
                            rx.icon("upload", size=15, color="var(--red-10)"),
                        ),
                        rx.text(
                            "Click or drop a photo (PNG, JPG, WEBP)",
                            size="2",
                            color="var(--red-11)",
                            weight="medium",
                        ),
                        spacing="2",
                        align="center",
                        justify="center",
                        width="100%",
                    ),
                    id="product_photo_upload",
                    accept={
                        "image/png": [".png"],
                        "image/jpeg": [".jpg", ".jpeg"],
                        "image/webp": [".webp"],
                        "image/gif": [".gif"],
                    },
                    max_files=1,
                    multiple=False,
                    on_drop=AdminState.handle_product_image_upload(
                        rx.upload_files(upload_id="product_photo_upload")
                    ),
                    border="1px dashed var(--red-a7)",
                    border_radius="8px",
                    padding="0.65rem",
                    background="var(--red-a2)",
                    cursor="pointer",
                    width="100%",
                ),
                rx.input(
                    placeholder="Or paste an image URL (https://...)",
                    value=AdminState.form_image_url,
                    on_change=AdminState.set_form_image_url,
                    size="2",
                    width="100%",
                ),
                spacing="2",
                flex="1",
                min_width="180px",
                width="100%",
            ),
            gap="3",
            align="center",
            width="100%",
            wrap="wrap",
        ),
        spacing="2",
        width="100%",
    )


def product_form_modal() -> rx.Component:
    """Modal dialog for adding a new product or editing an existing product."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                rx.cond(
                    AdminState.editing_product_id == 0,
                    "Add New Inventory Item",
                    "Edit Inventory Item",
                )
            ),
            rx.dialog.description(
                "Configure product details, photo, pricing, stock levels, and alert thresholds.",
                size="2",
                margin_bottom="1rem",
            ),
            rx.vstack(
                rx.cond(
                    AdminState.form_error != "",
                    rx.callout(
                        AdminState.form_error,
                        icon="triangle-alert",
                        color_scheme="red",
                        width="100%",
                        size="1",
                    ),
                ),
                _photo_upload_section(),
                rx.grid(
                    rx.vstack(
                        rx.text("Product Name *", size="2", weight="medium"),
                        rx.input(
                            placeholder="e.g., Sony WH-1000XM5 Headphones",
                            value=AdminState.form_name,
                            on_change=AdminState.set_form_name,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("SKU Code", size="2", weight="medium"),
                        rx.input(
                            placeholder="Auto-generated if blank",
                            value=AdminState.form_sku,
                            on_change=AdminState.set_form_sku,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    columns=rx.breakpoints(initial="1", sm="2"),
                    spacing="3",
                    width="100%",
                ),
                rx.grid(
                    rx.vstack(
                        rx.text("Category *", size="2", weight="medium"),
                        rx.select(
                            PRODUCT_CATEGORIES,
                            value=AdminState.form_category,
                            on_change=AdminState.set_form_category,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Stock Status Tagging", size="2", weight="medium"),
                        rx.select(
                            ["auto", "in_stock", "low_stock", "overstock"],
                            value=AdminState.form_status_override,
                            on_change=AdminState.set_form_status_override,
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
                    rx.text("Description", size="2", weight="medium"),
                    rx.text_area(
                        placeholder="Short product description shown on the storefront...",
                        value=AdminState.form_description,
                        on_change=AdminState.set_form_description,
                        width="100%",
                        rows="2",
                    ),
                    spacing="1",
                    width="100%",
                ),
                rx.grid(
                    rx.vstack(
                        rx.text("Price (PHP ₱) *", size="2", weight="medium"),
                        rx.input(
                            type="number",
                            step="0.01",
                            min="0",
                            placeholder="1500.00",
                            value=AdminState.form_price,
                            on_change=AdminState.set_form_price,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Stock Quantity *", size="2", weight="medium"),
                        rx.input(
                            type="number",
                            min="0",
                            placeholder="20",
                            value=AdminState.form_stock,
                            on_change=AdminState.set_form_stock,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    columns="2",
                    spacing="3",
                    width="100%",
                ),
                rx.grid(
                    rx.vstack(
                        rx.text("Low Stock Threshold", size="2", weight="medium"),
                        rx.input(
                            type="number",
                            min="0",
                            value=AdminState.form_low_threshold,
                            on_change=AdminState.set_form_low_threshold,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    rx.vstack(
                        rx.text("Overstock Threshold", size="2", weight="medium"),
                        rx.input(
                            type="number",
                            min="1",
                            value=AdminState.form_overstock_threshold,
                            on_change=AdminState.set_form_overstock_threshold,
                            width="100%",
                        ),
                        spacing="1",
                        width="100%",
                    ),
                    columns="2",
                    spacing="3",
                    width="100%",
                ),
                rx.hstack(
                    rx.button(
                        "Cancel",
                        variant="soft",
                        color_scheme="gray",
                        on_click=AdminState.close_product_modal,
                        cursor="pointer",
                    ),
                    rx.button(
                        rx.icon("save", size=15),
                        rx.cond(
                            AdminState.editing_product_id == 0,
                            "Create Product",
                            "Save Changes",
                        ),
                        color_scheme="red",
                        on_click=AdminState.save_product,
                        cursor="pointer",
                    ),
                    justify="end",
                    spacing="3",
                    width="100%",
                    padding_top="0.5rem",
                ),
                spacing="3",
                width="100%",
            ),
            max_width="580px",
            width="95vw",
            max_height="90vh",
            overflow_y="auto",
        ),
        open=AdminState.product_modal_open,
        on_open_change=AdminState.set_product_modal_open,
    )


def delete_confirm_modal() -> rx.Component:
    """Confirmation dialog before permanently deleting a product."""
    return rx.alert_dialog.root(
        rx.alert_dialog.content(
            rx.alert_dialog.title("Permanently Delete Product?"),
            rx.alert_dialog.description(
                rx.text(
                    "Are you sure you want to permanently delete ",
                    rx.text(AdminState.delete_target_name, weight="bold", as_="span"),
                    "? If you want to hide it from the storefront without losing records, use Archive instead.",
                ),
                size="2",
            ),
            rx.hstack(
                rx.button(
                    "Cancel",
                    variant="soft",
                    color_scheme="gray",
                    on_click=AdminState.close_delete_modal,
                    cursor="pointer",
                ),
                rx.button(
                    rx.icon("trash-2", size=15),
                    "Delete Permanently",
                    color_scheme="red",
                    on_click=AdminState.confirm_delete_product,
                    cursor="pointer",
                ),
                justify="end",
                spacing="3",
                margin_top="1rem",
            ),
            max_width="440px",
            width="92vw",
        ),
        open=AdminState.delete_modal_open,
    )
