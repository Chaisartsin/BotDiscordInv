"""Write an automatic source-freshness monitoring report for approved RAG rows."""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.RAG_Store import corpus_language_counts, monitor_source_freshness


def main() -> int:
    report = monitor_source_freshness(write_report=True)
    try:
        report["corpus"] = corpus_language_counts()
    except ValueError as exc:
        report["corpus_error"] = str(exc)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
