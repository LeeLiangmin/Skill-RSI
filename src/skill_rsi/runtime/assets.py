"""Package-internal asset locator (replaces legacy REPO_ROOT assumptions)."""

from __future__ import annotations

from pathlib import Path


def get_package_root() -> Path:
    """Return installed/editable `skill_rsi` package root directory."""
    return Path(__file__).resolve().parents[1]


def get_assets_dir() -> Path:
    """Return `skill_rsi/assets` directory."""
    return get_package_root() / "assets"


def get_runners_dir() -> Path:
    """Return packaged container runner scripts directory."""
    return get_assets_dir() / "runners"


def get_configs_dir() -> Path:
    """Return packaged default config templates and price tables directory."""
    return get_assets_dir() / "configs"


def get_base_agent_dockerfile_dir() -> Path:
    """Return packaged `docker/base-agent` build context directory."""
    return get_assets_dir() / "docker" / "base-agent"


def get_default_price_file() -> Path:
    """Return packaged `model-prices.json` path."""
    return get_configs_dir() / "model-prices.json"
