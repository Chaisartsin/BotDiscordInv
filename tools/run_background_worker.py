#!/usr/bin/env python3
"""Run one or more background jobs (charts, AI probes, registered handlers)."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bot.Job_Queue import process_one_job  # noqa: E402
from bot.Scale_Config import load_scale_config  # noqa: E402
from bot.User_Data import load_or_create_store  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="Process at most one job and exit")
    parser.add_argument("--max-jobs", type=int, default=0, help="Stop after N jobs (0 = unlimited)")
    parser.add_argument("--poll", type=float, default=None, help="Seconds between empty polls")
    args = parser.parse_args()

    load_or_create_store()
    config = load_scale_config()
    poll = float(args.poll if args.poll is not None else config.job_poll_seconds)
    processed = 0
    print(f"worker starting instance_id={config.instance_id}")
    while True:
        result = process_one_job(worker_id=config.instance_id)
        if result is None:
            if args.once:
                return 0
            time.sleep(max(0.1, poll))
            continue
        processed += 1
        job = result.get("job") or {}
        outcome = result.get("outcome") or {}
        print(
            f"job_id={job.get('job_id')} type={job.get('job_type')} "
            f"status={outcome.get('status')} handled={result.get('handled')}"
        )
        if args.once or (args.max_jobs and processed >= args.max_jobs):
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
