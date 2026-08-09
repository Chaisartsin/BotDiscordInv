"""Owner-run static localization and accessibility audit.

Usage from the project root:
    python tools/run_accessibility_audit.py

This script parses source only. It does not start the bot, call Discord, or modify data.
The mobile and screen-reader checks it prints must still be completed in real clients.
"""

from __future__ import annotations

import ast
from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.Accessibility_Audit import is_emoji_only, source_has_chart_text_alternative
from bot.Localization import COPY, SUPPORTED_LANGUAGES
from bot.Localization_Audit import developer_localization_report


MAIN_PATH = PROJECT_ROOT / "bot" / "Main.py"


def _literal_string(node: ast.AST | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _button_findings(tree: ast.AST) -> list[str]:
    findings: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            name = ast.unparse(decorator.func)
            if not name.endswith("discord.ui.button"):
                continue
            keywords = {item.arg: item.value for item in decorator.keywords if item.arg}
            label = _literal_string(keywords.get("label"))
            emoji = _literal_string(keywords.get("emoji"))
            location = f"Main.py:{getattr(decorator, 'lineno', '?')} ({node.name})"
            if label is None:
                findings.append(f"ERROR {location}: button has no literal text label.")
                continue
            if not label.strip():
                findings.append(f"ERROR {location}: button label is empty.")
            elif is_emoji_only(label):
                findings.append(f"ERROR {location}: button label communicates only with symbols or emoji.")
            if len(label) > 80:
                findings.append(f"ERROR {location}: label has {len(label)} characters; Discord allows 80.")
            elif len(label) > 32:
                findings.append(f"REVIEW {location}: {len(label)}-character label may wrap on a narrow phone.")
            if emoji and not label.strip():
                findings.append(f"ERROR {location}: emoji has no screen-reader text alternative.")
    return findings


def _chart_findings(tree: ast.AST, source: str) -> list[str]:
    lines = source.splitlines()
    findings: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        chart_calls = [
            item
            for item in ast.walk(node)
            if isinstance(item, ast.Call)
            and isinstance(item.func, ast.Attribute)
            and item.func.attr == "set_image"
        ]
        if not chart_calls:
            continue
        start = max(0, node.lineno - 1)
        end = getattr(node, "end_lineno", node.lineno)
        function_source = "\n".join(lines[start:end])
        if not source_has_chart_text_alternative(function_source):
            findings.append(
                f"ERROR Main.py:{node.lineno} ({node.name}): chart has no recognized text alternative in the same flow."
            )
    return findings


def main() -> int:
    source = MAIN_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(MAIN_PATH))
    findings = []
    localization = developer_localization_report()
    findings.extend(
        f"ERROR localization: {finding}"
        for finding in localization["findings"]
    )
    findings.extend(_button_findings(tree))
    findings.extend(_chart_findings(tree, source))

    print("Localization catalog")
    print(f"  {len(COPY)} keys × {len(SUPPORTED_LANGUAGES)} languages")
    print(f"  {localization['lesson_count']} bilingual lessons checked")
    print(f"  {localization['asset_count']} bilingual market assets checked")
    print(
        f"  {localization['market_event_count']} bilingual company-event labels checked"
    )
    print("Static findings")
    if findings:
        for finding in findings:
            print(f"  {finding}")
    else:
        print("  No static errors or mobile-review warnings found.")

    print("\nManual client checks still required")
    print("  1. English and Thai: /profile, learning rankings, /dashboard, confirmations, and recoverable errors.")
    print("  2. Android and iOS Discord: portrait view, largest system text, and compact screen width.")
    print("  3. VoiceOver or TalkBack: read every navigation control in order and confirm its action is named.")
    print("  4. Wait for a test menu to expire; confirm it names the slash command that reopens the menu.")
    print("  5. Run /simulate in visual and text-only modes; compare the chart with its written alternative.")
    return 1 if any(item.startswith("ERROR") for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
