"""Tests for the dlt GitHub issues pipeline."""

import os
from unittest.mock import MagicMock, patch

import dlt
import pytest

from pipelines.github_pipeline import github_issues_source, _parse_link_header


SAMPLE_ISSUES = [
    {
        "id": 1,
        "number": 101,
        "title": "Bug: something broken",
        "state": "open",
        "body": "This is the issue body",
        "updated_at": "2024-06-01T12:00:00Z",
        "created_at": "2024-06-01T10:00:00Z",
    },
    {
        "id": 2,
        "number": 102,
        "title": "Feature request",
        "state": "closed",
        "body": "Please add this feature",
        "updated_at": "2024-06-02T12:00:00Z",
        "created_at": "2024-06-02T10:00:00Z",
    },
]


def _make_pipeline(name: str, tmpdir: str) -> dlt.Pipeline:
    """Create a dlt pipeline with isolated working directory."""
    db_path = os.path.join(tmpdir, f"{name}.duckdb")
    return dlt.pipeline(
        pipeline_name=name,
        destination=dlt.destinations.duckdb(credentials=db_path),
        dataset_name="test_data",
        pipelines_dir=os.path.join(tmpdir, ".dlt_pipelines"),
    )


class TestParseLinkHeader:
    def test_parses_next_link(self):
        header = '<https://api.github.com/repos/x/y/issues?page=2>; rel="next", <https://api.github.com/repos/x/y/issues?page=5>; rel="last"'
        links = _parse_link_header(header)
        assert links["next"] == "https://api.github.com/repos/x/y/issues?page=2"
        assert links["last"] == "https://api.github.com/repos/x/y/issues?page=5"

    def test_empty_header(self):
        assert _parse_link_header("") == {}


class TestGithubIssuesSource:
    @patch("pipelines.github_pipeline.requests.get")
    def test_yields_issues(self, mock_get, tmp_path):
        """Test that the source yields issues from the API."""
        mock_response = MagicMock()
        mock_response.json.return_value = SAMPLE_ISSUES
        mock_response.headers = {"Link": ""}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        source = github_issues_source(
            owner="test-owner",
            repo="test-repo",
            access_token="fake-token",
        )

        pipeline = _make_pipeline("test_github", str(tmp_path))
        info = pipeline.run(source)

        assert info.loads_ids
        mock_get.assert_called_once()

    @patch("pipelines.github_pipeline.requests.get")
    def test_follows_pagination(self, mock_get, tmp_path):
        """Test that pagination via Link headers works."""
        page1_response = MagicMock()
        page1_response.json.return_value = [SAMPLE_ISSUES[0]]
        page1_response.headers = {
            "Link": '<https://api.github.com/repos/x/y/issues?page=2>; rel="next"'
        }
        page1_response.raise_for_status.return_value = None

        page2_response = MagicMock()
        page2_response.json.return_value = [SAMPLE_ISSUES[1]]
        page2_response.headers = {"Link": ""}
        page2_response.raise_for_status.return_value = None

        mock_get.side_effect = [page1_response, page2_response]

        source = github_issues_source(
            owner="test-owner",
            repo="test-repo",
            access_token="fake-token",
        )

        pipeline = _make_pipeline("test_pagination", str(tmp_path))
        info = pipeline.run(source)

        assert info.loads_ids
        assert mock_get.call_count == 2

    @patch("pipelines.github_pipeline.requests.get")
    def test_incremental_deduplication(self, mock_get, tmp_path):
        """Test that merge write_disposition deduplicates by id."""
        mock_response = MagicMock()
        mock_response.json.return_value = SAMPLE_ISSUES
        mock_response.headers = {"Link": ""}
        mock_response.raise_for_status.return_value = None
        mock_get.return_value = mock_response

        pipeline = _make_pipeline("test_dedup", str(tmp_path))

        # Load same data twice
        source1 = github_issues_source(
            owner="test-owner", repo="test-repo", access_token="fake-token"
        )
        pipeline.run(source1)

        source2 = github_issues_source(
            owner="test-owner", repo="test-repo", access_token="fake-token"
        )
        pipeline.run(source2)

        # Check that rows are deduplicated (merge on id)
        with pipeline.sql_client() as client:
            result = client.execute_sql("SELECT COUNT(*) FROM issues")
            count = result[0][0]
        assert count == 2  # Not 4
