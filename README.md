# dlt + Dagster: GitHub Issues Pipeline

Data ingestion pipeline that loads GitHub issues into DuckDB using [dlt](https://dlthub.com) and [Dagster](https://dagster.io).

## Setup

```bash
# Clone and enter the project
cd dlt_dagster_project

# Install with uv
uv venv
uv pip install -e ".[dev]"

# Copy and configure environment variables
cp .env.example .env
# Edit .env with your GitHub token (optional but recommended)
```

## Run Locally

```bash
# Quick start
bash scripts/run_local.sh

# Or manually
uv run dagster dev -f definitions.py
```

Open http://localhost:3000 and materialize the `github_issues` asset.

## Run Tests

```bash
uv run pytest tests/ -v
```

## Docker

```bash
cd docker
docker compose up --build
```

## Cloud Deployment

To switch destinations, install the relevant dlt extra and update the pipeline destination:

| Destination | Install | Config |
|---|---|---|
| BigQuery | `uv pip install "dlt[bigquery]"` | Set `destination="bigquery"` |
| Snowflake | `uv pip install "dlt[snowflake]"` | Set `destination="snowflake"` |
| Redshift | `uv pip install "dlt[redshift]"` | Set `destination="redshift"` |

For **Dagster Cloud**, deploy via `dagster-cloud ci` or the GitHub Action. See [Dagster Cloud docs](https://docs.dagster.io/dagster-cloud).

## Project Structure

```
├── assets/              # Dagster asset definitions
├── config/              # Run configs (local, cloud)
├── docker/              # Docker + Compose
├── jobs/                # Dagster jobs and schedules
├── pipelines/           # dlt source and pipeline
├── resources/           # Dagster resources
├── scripts/             # Helper scripts
├── sensors/             # Dagster sensors
├── tests/               # Tests
├── .dlt/                # dlt configuration
├── definitions.py       # Dagster entry point
└── pyproject.toml       # Project metadata
```
