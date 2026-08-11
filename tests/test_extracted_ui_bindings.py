"""Guard extracted UI packages against unbound Main/domain dependencies."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path

from bot import Main
from bot import ui_common


EXTRACTED_MODULES = (
    Main.embeds_settings,
    Main.embeds_command_center,
    Main.embeds_learning,
    Main.embeds_portfolio,
    Main.embeds_research,
    Main.embeds_administration,
    Main.embeds_profile,
    Main.views_settings,
    Main.views_command_center,
    Main.views_research,
    Main.views_profile,
    Main.portfolio_ui,
    Main.administration_ui,
    Main.learning_ui,
    Main.simulation_ui,
)

# Live Discord failures after the Main split — must stay bound.
REQUIRED_CALLABLES = {
    "views.profile": ("learn", "leaderboard", "profile"),
    "views.research": ("askinvest", "dailynews", "invest", "glossary"),
    "learning.ui": (
        "record_lesson_open",
        "set_learning_goal",
        "complete_onboarding",
        "record_quiz_attempt",
        "record_lesson_assessment",
        "record_capstone_assessment",
        "record_learning_activity",
    ),
    "embeds.command_center": ("COMMAND_BY_NAME", "CATEGORY_BY_ID", "find_command"),
    "administration.ui": (
        "rebuildkb",
        "consume_user_rate_limit",
        "learning_dashboard",
        "adjust_user_money",
        "open_incorrect_answer_reviews",
        "open_unanswered_submissions",
    ),
    "embeds.learning": ("EXPERIENCE_LABELS", "TUTORIAL_PAGES"),
    "embeds.portfolio": ("benchmark_quote", "REFLECTION_CHANGE_LABELS"),
    "portfolio.ui": (
        "analyze_portfolio_risk",
        "portfolio_monthly_statement",
        "save_trade_reflection",
        "paper_buy",
        "paper_sell",
    ),
    "simulation.ui": ("FeedbackError", "generate_news"),
    "views.command_center": ("FeedbackError",),
    "embeds.administration": ("load_bot_admin_ids",),
}


def _module_key(module) -> str:
    name = module.__name__.removeprefix("bot.")
    return name


class ExtractedUIBindingTests(unittest.TestCase):
    def test_required_extracted_symbols_are_bound(self) -> None:
        by_key = {_module_key(module): module for module in EXTRACTED_MODULES}
        missing = []
        for key, names in REQUIRED_CALLABLES.items():
            module = by_key[key]
            for name in names:
                value = getattr(module, name, None)
                if value is None:
                    missing.append(f"{key}.{name}")
                    continue
                if name.isupper() or name.endswith("_LABELS") or name.endswith("_PAGES"):
                    continue
                if name in {"COMMAND_BY_NAME", "CATEGORY_BY_ID", "FeedbackError"}:
                    continue
                # Slash commands are Command objects; handlers are callables.
                if not callable(value) and not hasattr(value, "callback"):
                    missing.append(f"{key}.{name} (not callable)")
        self.assertEqual(missing, [], msg=f"Unbound extracted UI symbols: {missing}")

    def test_configure_keeps_ui_common_helpers_alive(self) -> None:
        Main.configure_extracted_ui()
        for module in EXTRACTED_MODULES:
            for name in (
                "LESSONS",
                "TUTORIAL_PAGES",
                "get_portfolio_state",
                "record_lesson_open",
                "summarize_beta_feedback",
            ):
                if not hasattr(module, name):
                    continue
                self.assertIsNotNone(
                    getattr(module, name),
                    msg=f"{module.__name__}.{name} was left unbound",
                )

    def test_no_used_none_stubs_in_extracted_sources(self) -> None:
        """Fail if extracted modules still reference names assigned only to None."""
        root = Path(Main.__file__).resolve().parent
        paths = (
            list((root / "embeds").glob("*.py"))
            + list((root / "views").glob("*.py"))
            + [
                root / "learning" / "ui.py",
                root / "portfolio" / "ui.py",
                root / "simulation" / "ui.py",
                root / "administration" / "ui.py",
            ]
        )
        ui_common_names = set(getattr(ui_common, "__all__", []))
        problems: list[str] = []
        for path in paths:
            if path.name.startswith("_"):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            none_only: set[str] = set()
            defined: set[str] = set()
            for node in tree.body:
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if (
                            isinstance(target, ast.Name)
                            and isinstance(node.value, ast.Constant)
                            and node.value.value is None
                        ):
                            none_only.add(target.id)
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    defined.add(node.name)
                    none_only.discard(node.name)
            used: set[str] = set()

            class Visitor(ast.NodeVisitor):
                def visit_Name(self, node: ast.Name) -> None:
                    if isinstance(node.ctx, ast.Load) and node.id in none_only:
                        used.add(node.id)
                    self.generic_visit(node)

            Visitor().visit(tree)
            # Runtime configure must bind these; assert they are bound now.
            module_name = f"bot.{path.relative_to(root).with_suffix('').as_posix().replace('/', '.')}"
            module = next(
                (item for item in EXTRACTED_MODULES if item.__name__ == module_name),
                None,
            )
            if module is None:
                continue
            for name in sorted(used):
                if name in defined:
                    continue
                # Populated later in run_bot() / optional integrations.
                if name in {"AI", "MODEL_ID", "DATA_DIR", "STRUCTURED_LOGGER"}:
                    continue
                value = getattr(module, name, None)
                if value is None:
                    problems.append(f"{module_name}.{name}")
        self.assertEqual(problems, [], msg=f"Still-None extracted symbols: {problems}")


if __name__ == "__main__":
    unittest.main()
