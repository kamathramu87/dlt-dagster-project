"""Sensor for monitoring pipeline run failures."""

import logging

from dagster import (
    RunFailureSensorContext,
    run_failure_sensor as dagster_run_failure_sensor,
)

logger = logging.getLogger(__name__)


@dagster_run_failure_sensor
def run_failure_sensor(context: RunFailureSensorContext):
    """Log details when a pipeline run fails."""
    logger.error(
        "Run %s of job %s failed. Error: %s",
        context.dagster_run.run_id,
        context.dagster_run.job_name,
        context.failure_event.message if context.failure_event else "Unknown",
    )
