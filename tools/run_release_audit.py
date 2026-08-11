"""Read-only Priority 12 release audit.

This script parses source files only. It does not import ``bot.Main``, contact
Discord or the AI provider, start the bot, or modify learner data. It verifies
the statically discoverable command/component contract and prints the remaining
Discord client journeys for the owner to execute.
"""

from __future__ import annotations

import ast
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAIN_PATH = PROJECT_ROOT / "bot" / "Main.py"
COMMANDS_PATH = PROJECT_ROOT / "bot" / "Commands.py"
SIMULATION_PATH = PROJECT_ROOT / "bot" / "Simulation_Interactions.py"
PORTFOLIO_PATH = PROJECT_ROOT / "bot" / "Portfolio_Interactions.py"
USER_DATA_PATH = PROJECT_ROOT / "bot" / "User_Data.py"
INVEST_LOGIC_PATH = PROJECT_ROOT / "bot" / "Invest_Logic.py"
LEARNING_CONTENT_PATH = PROJECT_ROOT / "bot" / "Learning_Content.py"
LEARNING_UI_PATH = PROJECT_ROOT / "bot" / "learning" / "ui.py"
UI_PACKAGE_ROOTS = (
    PROJECT_ROOT / "bot" / "views",
    PROJECT_ROOT / "bot" / "embeds",
    PROJECT_ROOT / "bot" / "learning",
    PROJECT_ROOT / "bot" / "portfolio",
    PROJECT_ROOT / "bot" / "simulation",
    PROJECT_ROOT / "bot" / "administration",
)

EXPECTED_COMMANDS = {
    "about",
    "dashboard",
    "help",
    "learn",
    "portfolio",
    "profile",
    "research",
    "settings",
    "simulate",
    "start",
}
EXPECTED_PUBLIC_COMMANDS = {"about", "help", "settings", "start"}


def _constant_string(node: ast.AST | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _decorator_name(decorator: ast.AST) -> str:
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    try:
        return ast.unparse(target)
    except Exception:
        return ""


def _slash_commands(tree: ast.AST) -> dict[str, ast.AsyncFunctionDef]:
    commands: dict[str, ast.AsyncFunctionDef] = {}
    for node in ast.walk(tree):
        if not isinstance(node, ast.AsyncFunctionDef):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            if not _decorator_name(decorator).endswith("bot.tree.command"):
                continue
            keywords = {item.arg: item.value for item in decorator.keywords if item.arg}
            command_name = _constant_string(keywords.get("name")) or node.name
            commands[command_name] = node
    return commands


def _component_inventory(tree: ast.AST) -> tuple[list[str], list[str]]:
    inventory: list[str] = []
    findings: list[str] = []
    for node in tree.body:
        if not isinstance(node, ast.ClassDef):
            continue
        kind = next(
            (suffix for suffix in ("View", "Modal", "Select") if node.name.endswith(suffix)),
            None,
        )
        if kind is None:
            continue
        controls: list[str] = []
        has_callback = False
        member_names = {
            member.name
            for member in node.body
            if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        initializer = next(
            (
                member
                for member in node.body
                if isinstance(member, ast.FunctionDef) and member.name == "__init__"
            ),
            None,
        )
        direct_attributes: set[str] = set()
        if initializer is not None:
            for assignment in ast.walk(initializer):
                targets: list[ast.AST] = []
                if isinstance(assignment, ast.Assign):
                    targets.extend(assignment.targets)
                elif isinstance(assignment, ast.AnnAssign):
                    targets.append(assignment.target)
                pending_targets = list(targets)
                while pending_targets:
                    target = pending_targets.pop()
                    if isinstance(target, (ast.Tuple, ast.List)):
                        pending_targets.extend(target.elts)
                    elif (
                        isinstance(target, ast.Attribute)
                        and isinstance(target.value, ast.Name)
                        and target.value.id == "self"
                    ):
                        direct_attributes.add(target.attr)
        for member in node.body:
            if isinstance(member, ast.AsyncFunctionDef) and member.name == "callback":
                has_callback = True
            if not isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in member.decorator_list:
                if _decorator_name(decorator).endswith("discord.ui.button"):
                    controls.append(member.name)
                    if not isinstance(member, ast.AsyncFunctionDef):
                        findings.append(
                            f"ERROR Main.py:{member.lineno} {node.name}.{member.name} must be async."
                        )
        if kind == "Select" and not has_callback:
            findings.append(f"ERROR Main.py:{node.lineno} {node.name} has no async callback.")
        if initializer is not None:
            for candidate in ast.walk(initializer):
                if not (
                    isinstance(candidate, ast.Attribute)
                    and isinstance(candidate.value, ast.Attribute)
                    and isinstance(candidate.value.value, ast.Name)
                    and candidate.value.value.id == "self"
                    and candidate.attr in {"label", "disabled", "placeholder", "options"}
                ):
                    continue
                control_name = candidate.value.attr
                if control_name not in member_names and control_name not in direct_attributes:
                    findings.append(
                        f"ERROR Main.py:{candidate.lineno} {node.name} references "
                        f"missing UI control self.{control_name}."
                    )
        inventory.append(
            f"{node.name}: " + (", ".join(controls) if controls else "constructed controls/callback")
        )
    return inventory, findings


def _public_commands(commands_tree: ast.AST) -> set[str]:
    for node in ast.walk(commands_tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        if not any(isinstance(target, ast.Name) and target.id == "PUBLIC_COMMANDS" for target in targets):
            continue
        value = node.value
        if isinstance(value, ast.Call) and value.args:
            value = value.args[0]
        if isinstance(value, (ast.Set, ast.List, ast.Tuple)):
            return {
                item.value
                for item in value.elts
                if isinstance(item, ast.Constant) and isinstance(item.value, str)
            }
    return set()


def main() -> int:
    main_source = MAIN_PATH.read_text(encoding="utf-8")
    main_tree = ast.parse(main_source, filename=str(MAIN_PATH))
    commands_tree = ast.parse(
        COMMANDS_PATH.read_text(encoding="utf-8"),
        filename=str(COMMANDS_PATH),
    )
    simulation_source = SIMULATION_PATH.read_text(encoding="utf-8")
    portfolio_source = PORTFOLIO_PATH.read_text(encoding="utf-8")
    user_data_source = USER_DATA_PATH.read_text(encoding="utf-8")
    invest_logic_source = INVEST_LOGIC_PATH.read_text(encoding="utf-8")
    learning_content_source = LEARNING_CONTENT_PATH.read_text(encoding="utf-8")

    learning_ui_source = LEARNING_UI_PATH.read_text(encoding="utf-8") if LEARNING_UI_PATH.exists() else ""
    package_sources = [main_source, learning_ui_source]
    for root in UI_PACKAGE_ROOTS:
        if not root.exists():
            continue
        for path in sorted(root.rglob("*.py")):
            package_sources.append(path.read_text(encoding="utf-8"))
    combined_ui_source = "\n".join(package_sources)

    findings: list[str] = []
    commands = _slash_commands(main_tree)
    registered = set(commands)
    missing = EXPECTED_COMMANDS - registered
    unexpected = registered - EXPECTED_COMMANDS
    if missing:
        findings.append(f"ERROR missing slash commands: {', '.join(sorted(missing))}")
    if unexpected:
        findings.append(f"ERROR undocumented slash commands: {', '.join(sorted(unexpected))}")
    for name, node in sorted(commands.items()):
        if not node.body:
            findings.append(f"ERROR /{name} has no handler body.")

    public_commands = _public_commands(commands_tree)
    if public_commands != EXPECTED_PUBLIC_COMMANDS:
        findings.append(
            "ERROR public command gate differs from the required set: "
            + ", ".join(sorted(public_commands))
        )

    required_source_contracts = {
        "global app-command error handler": "ERROR_REPORTER.install(bot.tree)",
        "tutorial lesson gate": 'if not progress["onboarding_complete"]',
        "prepared simulation position limit": "cap = prepared.position_limit",
        "AI startup degradation": 'STRUCTURED_LOGGER.exception("ai_startup_degraded"',
        "guided tutorial practice": "handle_practice",
        "tutorial checkpoint": "handle_checkpoint_answer",
        "checkpoint completion persistence": "complete_onboarding(self.user_id, self.username, store_path)",
        "one-time command-tree synchronization": 'if not getattr(bot, "_command_tree_synced", False)',
        "discord.py absent-view compatibility": 'kwargs.pop("view", None)',
    }
    package_only_contracts = {
        "guided tutorial practice",
        "tutorial checkpoint",
        "checkpoint completion persistence",
    }
    for label, marker in required_source_contracts.items():
        haystack = combined_ui_source if label in package_only_contracts else main_source
        if label in package_only_contracts and marker not in combined_ui_source:
            findings.append(f"ERROR missing {label} contract.")
        elif label not in package_only_contracts and marker not in haystack:
            findings.append(f"ERROR missing {label} contract.")
    if "await asyncio.to_thread" not in main_source or "SIMULATION_INTERACTIONS.prepare" not in main_source:
        findings.append("ERROR missing simulation AI off event loop contract.")
    if "asyncio.to_thread(refresh_daily_news_real" not in main_source:
        findings.append("ERROR missing news AI off event loop contract.")
    if "position_limit=cap" not in simulation_source:
        findings.append("ERROR prepared simulation does not expose its position limit.")
    if "apply_simulation_result(" not in simulation_source:
        findings.append("ERROR simulation completion does not use the atomic result update.")
    if "def apply_simulation_result(" not in user_data_source:
        findings.append("ERROR atomic simulation result persistence is missing.")
    if "def _require_onboarding(" not in portfolio_source:
        findings.append("ERROR portfolio service mutations do not enforce tutorial completion.")
    if "TUTORIAL_CHECKPOINTS" not in learning_content_source:
        findings.append("ERROR tutorial checkpoint content is missing.")
    if 'choice_upper not in {"BUY", "HOLD"}' not in invest_logic_source:
        findings.append("ERROR beginner engine does not reject short-selling actions.")
    if 'label="Sell"' in main_source:
        findings.append("ERROR a beginner scenario Sell button is still registered.")

    components: list[str] = []
    component_findings: list[str] = []
    ui_paths = [MAIN_PATH]
    for root in UI_PACKAGE_ROOTS:
        if root.exists():
            ui_paths.extend(sorted(root.rglob("*.py")))
    for path in ui_paths:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        inventory, path_findings = _component_inventory(tree)
        prefix = path.relative_to(PROJECT_ROOT).as_posix()
        components.extend(f"{prefix}:{item}" for item in inventory)
        component_findings.extend(
            finding.replace("Main.py:", f"{prefix}:") for finding in path_findings
        )
    findings.extend(component_findings)

    print("Priority 12 static release audit")
    print("Slash commands")
    for name in sorted(commands):
        print(f"  /{name} -> {commands[name].name} (Main.py:{commands[name].lineno})")
    print(f"Public before enrollment: {', '.join('/' + item for item in sorted(public_commands))}")
    print(f"Discord UI classes discovered: {len(components)}")
    for item in components:
        print(f"  {item}")

    print("Static findings")
    if findings:
        for finding in findings:
            print(f"  {finding}")
    else:
        print("  No static release-contract errors found.")

    print("Manual Discord checks still required")
    print("  Follow docs/RELEASE_CHECKLIST.md and docs/BEGINNER_TUTORIAL.md in English and Thai.")
    print("  Static analysis cannot prove that Discord accepted or rendered an interaction.")
    return 1 if any(item.startswith("ERROR") for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
