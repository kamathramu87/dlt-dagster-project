"""Dagster job and schedule for GitHub issues ingestion."""

from dagster import define_asset_job, ScheduleDefinition, AssetSelection

github_ingestion_job = define_asset_job(
    name="github_ingestion_job",
    selection=AssetSelection.groups("github"),
    description="Ingest GitHub issues into DuckDB via dlt",
)

github_daily_schedule = ScheduleDefinition(
    job=github_ingestion_job,
    cron_schedule="0 2 * * *",  # 02:00 UTC daily
    name="github_daily_schedule",
    description="Daily ingestion of GitHub issues at 02:00 UTC",
)
