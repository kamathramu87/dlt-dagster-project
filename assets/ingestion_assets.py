"""Dagster assets for GitHub issues ingestion via dlt."""

import os
from pathlib import Path

import yaml
from dagster import AssetExecutionContext, AssetKey
from dagster_dlt import DagsterDltResource, DagsterDltTranslator, dlt_assets
from dlt.extract.resource import DltResource
import dlt

from pipelines.github_pipeline import github_issues_source

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "assets.yaml"
SECRETS_DIR = Path("/mnt/secrets")


def _read_secret(name: str, default: str = "") -> str:
    """Read a secret from CSI-mounted file, falling back to env var."""
    secret_file = SECRETS_DIR / name
    if secret_file.is_file():
        return secret_file.read_text().strip()
    return os.environ.get(name, default)


class PrefixedDltTranslator(DagsterDltTranslator):
    """Adds a prefix to asset keys to avoid collisions across config entries."""

    def __init__(self, prefix: str):
        super().__init__()
        self._prefix = prefix

    def get_asset_key(self, resource: DltResource) -> AssetKey:
        return AssetKey([self._prefix, resource.name])


def _make_asset(entry: dict):
    """Factory that creates a dlt_assets-decorated function for one config entry."""

    @dlt_assets(
        dlt_source=github_issues_source(
            owner=entry["owner"],
            repo=entry["repo"],
            access_token=_read_secret("GITHUB_TOKEN"),
        ),
        dlt_pipeline=dlt.pipeline(
            pipeline_name=entry["name"],
            destination=os.environ.get("DLT_DESTINATION", "duckdb"),
            dataset_name="github_data",
        ),
        name=entry["name"],
        group_name=entry.get("group", "github"),
        dagster_dlt_translator=PrefixedDltTranslator(entry["name"]),
    )
    def _asset(context: AssetExecutionContext, dlt: DagsterDltResource):
        yield from dlt.run(context=context)

    return _asset


def load_assets_from_yaml(config_path: str | Path = DEFAULT_CONFIG_PATH) -> list:
    """Read asset definitions from a YAML file and return decorated asset functions."""
    config_path = Path(config_path)
    with open(config_path) as f:
        config = yaml.safe_load(f)

    return [_make_asset(entry) for entry in config["assets"]]


all_assets = load_assets_from_yaml()
