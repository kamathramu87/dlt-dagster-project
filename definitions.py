"""Dagster definitions entry point."""

from dagster import Definitions
from dagster_dlt import DagsterDltResource

from assets.ingestion_assets import all_assets
from jobs.ingestion_job import github_ingestion_job, github_daily_schedule
from sensors.pipeline_sensor import run_failure_sensor

defs = Definitions(
    assets=all_assets,
    resources={"dlt": DagsterDltResource()},
    jobs=[github_ingestion_job],
    schedules=[github_daily_schedule],
    sensors=[run_failure_sensor],
)
