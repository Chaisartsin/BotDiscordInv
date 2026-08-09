"""Print the English/Thai translation parity and Discord-length report."""

from __future__ import annotations

from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.Localization_Audit import (
    developer_localization_report,
    render_developer_localization_report,
)


def main() -> int:
    report = developer_localization_report()
    print(render_developer_localization_report(report), end="")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
