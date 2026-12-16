import os
import reflex as rx

_extra_kwargs = {}
if os.getenv("API_URL"):
    _extra_kwargs["api_url"] = os.getenv("API_URL")

config = rx.Config(
    app_name="techvault",
    db_url=os.getenv("DATABASE_URL", "sqlite:///techvault.db"),
    redis_url=os.getenv("REDIS_URL") or None,
    disable_plugins=[rx.plugins.SitemapPlugin],
    plugins=[
        rx.plugins.RadixThemesPlugin(
            theme=rx.theme(
                appearance="light",
                has_background=True,
                radius="large",
                accent_color="red",
                gray_color="mauve",
            )
        )
    ],
    **_extra_kwargs,
)
