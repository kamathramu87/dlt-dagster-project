"""dlt source and pipeline for ingesting GitHub issues."""

from typing import Iterator

import dlt
import requests


def _parse_link_header(link_header: str) -> dict[str, str]:
    """Parse GitHub Link header into a dict of rel -> url."""
    links = {}
    for part in link_header.split(","):
        section = part.strip().split(";")
        if len(section) == 2:
            url = section[0].strip().strip("<>")
            rel = section[1].strip().split("=")[1].strip('"')
            links[rel] = url
    return links


@dlt.source
def github_issues_source(
    owner: str = dlt.config.value,
    repo: str = dlt.config.value,
    access_token: str = dlt.secrets.value,
):
    """Source that yields GitHub issues with incremental loading."""

    @dlt.resource(
        primary_key="id",
        write_disposition="merge",
        columns={"body": {"data_type": "text"}},
    )
    def issues(
        updated_at: dlt.sources.incremental[str] = dlt.sources.incremental(
            "updated_at", initial_value="2000-01-01T00:00:00Z"
        ),
    ) -> Iterator[dict]:
        """Yield GitHub issues, paginated via Link headers."""
        headers = {"Accept": "application/vnd.github+json"}
        if access_token:
            pass
            # headers["Authorization"] = f"Bearer {access_token}"

        url = f"https://api.github.com/repos/{owner}/{repo}/issues"
        params = {
            "state": "all",
            "sort": "updated",
            "direction": "asc",
            "since": updated_at.last_value,
            "per_page": 100,
        }

        while url:
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()

            yield response.json()

            # Follow pagination via Link header
            link_header = response.headers.get("Link", "")
            links = _parse_link_header(link_header) if link_header else {}
            url = links.get("next")
            params = {}  # params are encoded in the next URL

    return issues


def create_pipeline(
    pipeline_name: str = "github_issues",
    destination: str = "duckdb",
    dataset_name: str = "github_data",
) -> dlt.Pipeline:
    """Factory function to create a configured dlt pipeline."""
    return dlt.pipeline(
        pipeline_name=pipeline_name,
        destination=destination,
        dataset_name=dataset_name,
    )
