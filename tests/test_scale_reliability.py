"""Load/concurrency tests for Priority 32 isolation guarantees."""

from __future__ import annotations

import asyncio
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bot import User_Data
from bot.Alerts import recover_stale_jobs
from bot.Async_Offload import run_blocking
from bot.Interaction_Safety import consume_rate_limit
from bot.Job_Queue import (
    JOB_STATUS_DEAD,
    JOB_STATUS_SUCCEEDED,
    enqueue_job,
    get_job,
    process_one_job,
)
from bot.Object_Storage import LocalObjectStorage, publish_chart_artifacts
from bot.Scale_Config import clear_scale_config_cache


class ScaleReliabilityTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        User_Data.CSV_PATH = Path(self.temporary_directory.name) / "users.csv"
        clear_scale_config_cache()
        User_Data.load_or_create_store()

    def tearDown(self):
        User_Data.CSV_PATH = self.original_csv_path
        clear_scale_config_cache()
        self.temporary_directory.cleanup()

    def test_schema_includes_jobs_and_alerts(self):
        self.assertEqual(User_Data.DATABASE_SCHEMA_VERSION, 5)
        self.assertEqual(User_Data.database_schema_version(), 5)

    def test_shared_rate_limit_is_atomic_under_concurrency(self):
        allowed = []

        def once(index: int) -> None:
            result = consume_rate_limit(
                "load-test-scope",
                "burst",
                limit=5,
                window_seconds=60,
                now=1_000.0 + (index * 0.001),
            )
            allowed.append(result["allowed"])

        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(once, range(20)))
        self.assertEqual(sum(1 for item in allowed if item), 5)
        self.assertEqual(sum(1 for item in allowed if not item), 15)

    def test_ai_job_failure_does_not_block_chart_jobs(self):
        failing = [
            enqueue_job("ai.probe", {"force_fail": True, "error": f"ai-{index}"}, max_attempts=1)
            for index in range(6)
        ]
        charts = [
            enqueue_job("chart.generate", {"scenario_seed": 900 + index}, max_attempts=1)
            for index in range(4)
        ]
        for _ in range(20):
            if process_one_job(worker_id="load-worker") is None:
                break
        for job_id in failing:
            job = get_job(job_id)
            self.assertIsNotNone(job)
            self.assertEqual(job["status"], JOB_STATUS_DEAD)
        for job_id in charts:
            job = get_job(job_id)
            self.assertIsNotNone(job)
            self.assertEqual(job["status"], JOB_STATUS_SUCCEEDED)
            self.assertTrue(job["result"].get("png_path"))

    def test_object_storage_publishes_chart_bytes(self):
        root = Path(self.temporary_directory.name) / "objects"
        storage = LocalObjectStorage(root=root, prefix="charts")
        sample = Path(self.temporary_directory.name) / "demo.png"
        sample.write_bytes(b"\x89PNG\r\n\x1a\nfake")
        key = storage.put_file(sample)
        self.assertTrue(storage.exists(key))
        self.assertEqual(storage.get_bytes(key), sample.read_bytes())
        published = publish_chart_artifacts(png_path=sample)
        self.assertTrue(published["png_storage_key"])

    def test_blocking_work_does_not_stall_event_loop(self):
        async def scenario() -> float:
            started = time.perf_counter()
            marker = {"done": False}

            async def heartbeat() -> None:
                await asyncio.sleep(0.05)
                marker["done"] = True

            async def heavy() -> None:
                await run_blocking(time.sleep, 0.2)

            await asyncio.gather(heartbeat(), heavy())
            self.assertTrue(marker["done"])
            return time.perf_counter() - started

        elapsed = asyncio.run(scenario())
        self.assertGreaterEqual(elapsed, 0.2)
        self.assertLess(elapsed, 0.45)

    def test_stale_running_jobs_are_recovered(self):
        job_id = enqueue_job("ai.probe", {"echo": "recover-me"}, max_attempts=3)
        from bot.Infra_Database import infra_connection

        with infra_connection() as connection:
            with connection:
                connection.execute(
                    """
                    UPDATE background_jobs
                    SET status = 'running', locked_by = 'dead-worker', locked_at = ?
                    WHERE job_id = ?
                    """,
                    (time.time() - 1_000.0, job_id),
                )
        recovered = recover_stale_jobs(older_than_seconds=60.0)
        self.assertGreaterEqual(recovered, 1)
        job = get_job(job_id)
        self.assertEqual(job["status"], "queued")


if __name__ == "__main__":
    unittest.main()
