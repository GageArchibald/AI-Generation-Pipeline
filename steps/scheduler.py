"""
steps/scheduler.py
Runs the pipeline on a daily schedule using the `schedule` library.
"""

import logging
import time
from typing import Callable

import schedule

log = logging.getLogger(__name__)


class Scheduler:
    def start(self, pipeline_fn: Callable, run_time: str = "09:00"):
        log.info(f"Scheduler started — running pipeline daily at {run_time}")
        schedule.every().day.at(run_time).do(pipeline_fn)

        # Run immediately on first start too
        log.info("Running pipeline now (initial run)...")
        pipeline_fn()

        while True:
            schedule.run_pending()
            time.sleep(60)
