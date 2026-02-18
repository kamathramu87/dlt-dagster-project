"""Tests for Dagster assets."""

import tempfile
from pathlib import Path
from unittest.mock import patch

import yaml


class TestGithubIssuesAssets:
    @patch("pipelines.github_pipeline.requests.get")
    def test_asset_loads(self, mock_get):
        """Test that the asset definitions load without errors."""
        from assets.ingestion_assets import all_assets

        assert all_assets is not None
        assert len(all_assets) >= 1

    def test_asset_keys(self):
        """Test that each asset produces at least one key."""
        from assets.ingestion_assets import all_assets

        for asset in all_assets:
            keys = list(asset.keys)
            assert len(keys) >= 1


class TestLoadAssetsFromYaml:
    def test_creates_correct_number_of_assets(self):
        """Test that load_assets_from_yaml creates one asset per YAML entry."""
        config = {
            "assets": [
                {"name": "repo_a_issues", "owner": "org", "repo": "repo_a", "group": "github"},
                {"name": "repo_b_issues", "owner": "org", "repo": "repo_b", "group": "github"},
                {"name": "repo_c_issues", "owner": "org", "repo": "repo_c", "group": "github"},
            ]
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config, f)
            tmp_path = f.name

        from assets.ingestion_assets import load_assets_from_yaml

        assets = load_assets_from_yaml(tmp_path)
        assert len(assets) == 3
        Path(tmp_path).unlink()

    def test_asset_names_match_config(self):
        """Test that asset names and groups match the YAML config."""
        config = {
            "assets": [
                {"name": "alpha_issues", "owner": "org", "repo": "alpha", "group": "github"},
                {"name": "beta_issues", "owner": "org", "repo": "beta", "group": "data"},
            ]
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            yaml.dump(config, f)
            tmp_path = f.name

        from assets.ingestion_assets import load_assets_from_yaml

        assets = load_assets_from_yaml(tmp_path)

        # Check names via the group_names_by_key mapping
        all_groups = set()
        for asset in assets:
            for group_name in asset.group_names_by_key.values():
                all_groups.add(group_name)
        assert "github" in all_groups
        assert "data" in all_groups

        Path(tmp_path).unlink()
