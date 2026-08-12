"""Lean shared imports for extracted Discord UI packages."""

from __future__ import annotations

import random  # noqa: F401

from .Learning_Content import (
    CURRICULUM_GROUPS,
    GLOSSARY,
    GLOSSARY_ENGLISH,
    LEARNING_GOALS,
    LESSONS,
    TUTORIAL_CHECKPOINTS,
    TUTORIAL_PAGES,
    TUTORIAL_PAGES_EN,
    curriculum_group_text,
    goal_related_lessons,
    learning_goal_label,
    lesson_numbers_for_group,
    lesson_terms,
    lesson_text,
    normalize_learning_goal,
)
from .Learning_Assessment import CAPSTONE_QUESTIONS, learning_state, normalize_assessment_record
from .Paper_Portfolio import (
    ASSETS,
    PortfolioError,
    benchmark_quote,
    buy_asset,
    market_snapshot,
    portfolio_monthly_statement,
    portfolio_snapshot,
    sell_asset,
)
from .Personalization import assessment_prompt_prefix
from .User_Data import (
    adjust_user_money,
    advance_portfolio_time,
    complete_onboarding,
    get_achievement_progress,
    get_daily_missions,
    get_portfolio_state,
    record_capstone_assessment,
    record_learning_activity,
    record_lesson_assessment,
    record_lesson_open,
    record_quiz_attempt,
    reset_student_all,
    reset_student_learning,
    reset_student_portfolio,
    reset_student_simulation,
    save_trade_reflection,
    save_tutorial_progress,
    set_learning_goal,
    set_student_learning_state,
)
from .Beta_Feedback import (
    FeedbackError,
    record_beta_feedback,
    recent_beta_feedback,
    summarize_beta_feedback,
)
from .Market_Realism import MARKET_CONDITIONS
from .Invest_Logic import Scenario, generate_news, generate_tip_and_reason
from .Trade_Journal import (
    DEFAULT_BUY_REASON,
    DEFAULT_RISK_PLAN,
    DEFAULT_SELL_REASON,
    REFLECTION_CHANGE_LABELS,
    normalize_trade_journal,
    process_outcome_message,
    record_buy_journal,
    record_sell_journal,
)
from .RAG_Quality import (
    category_label,
    open_incorrect_answer_reviews,
    open_unanswered_submissions,
    recent_rag_quality_events,
    record_rag_answer_feedback,
    record_unanswered_question_submission,
    summarize_rag_quality,
)
from .RAG_Store import get_knowledge_governance_status
from .Learning_Analytics import (
    analytics_event_counts,
    build_learning_analytics,
    format_learning_analytics,
    record_analytics_event,
)
from .Learning_Leaderboard import (
    LEADERBOARD_CATEGORIES,
    build_learning_leaderboard,
)
from .Administrative_Controls import collect_admin_health
from .Commands import inspect_command_tree
from .Command_Center import validate_command_coverage
from .Portfolio_Risk import analyze_portfolio_risk
from .Progression import bangkok_date_key

EXPERIENCE_LABELS = {
    "beginner": "มือใหม่",
    "familiar": "เคยลองมาบ้าง",
    "experienced": "มีประสบการณ์",
    "returning": "ผู้เล่นเดิม",
}

# Main slash/command handlers bound by configure_extracted_ui().
learn = None
leaderboard = None
askinvest = None
dailynews = None
invest = None
rebuildkb = None
glossary = None
profile = None
paper_buy = None
paper_sell = None
learning_dashboard = None
consume_user_rate_limit = None
load_bot_admin_ids = None

__all__ = [
    "ASSETS",
    "CAPSTONE_QUESTIONS",
    "CURRICULUM_GROUPS",
    "EXPERIENCE_LABELS",
    "FeedbackError",
    "GLOSSARY",
    "GLOSSARY_ENGLISH",
    "LEARNING_GOALS",
    "LESSONS",
    "MARKET_CONDITIONS",
    "PortfolioError",
    "REFLECTION_CHANGE_LABELS",
    "TUTORIAL_CHECKPOINTS",
    "TUTORIAL_PAGES",
    "TUTORIAL_PAGES_EN",
    "Scenario",
    "adjust_user_money",
    "advance_portfolio_time",
    "analytics_event_counts",
    "analyze_portfolio_risk",
    "askinvest",
    "assessment_prompt_prefix",
    "bangkok_date_key",
    "benchmark_quote",
    "build_learning_analytics",
    "build_learning_leaderboard",
    "buy_asset",
    "category_label",
    "collect_admin_health",
    "complete_onboarding",
    "save_tutorial_progress",
    "consume_user_rate_limit",
    "curriculum_group_text",
    "dailynews",
    "format_learning_analytics",
    "generate_news",
    "generate_tip_and_reason",
    "get_achievement_progress",
    "get_daily_missions",
    "get_knowledge_governance_status",
    "get_portfolio_state",
    "glossary",
    "goal_related_lessons",
    "inspect_command_tree",
    "invest",
    "LEADERBOARD_CATEGORIES",
    "leaderboard",
    "learn",
    "learning_dashboard",
    "learning_goal_label",
    "learning_state",
    "lesson_numbers_for_group",
    "lesson_terms",
    "lesson_text",
    "load_bot_admin_ids",
    "market_snapshot",
    "normalize_assessment_record",
    "normalize_learning_goal",
    "normalize_trade_journal",
    "open_incorrect_answer_reviews",
    "open_unanswered_submissions",
    "paper_buy",
    "paper_sell",
    "portfolio_monthly_statement",
    "portfolio_snapshot",
    "process_outcome_message",
    "profile",
    "random",
    "rebuildkb",
    "recent_beta_feedback",
    "recent_rag_quality_events",
    "record_analytics_event",
    "record_beta_feedback",
    "record_buy_journal",
    "record_capstone_assessment",
    "record_learning_activity",
    "record_lesson_assessment",
    "record_lesson_open",
    "record_quiz_attempt",
    "record_rag_answer_feedback",
    "record_sell_journal",
    "record_unanswered_question_submission",
    "reset_student_all",
    "reset_student_learning",
    "reset_student_portfolio",
    "reset_student_simulation",
    "save_trade_reflection",
    "sell_asset",
    "set_learning_goal",
    "set_student_learning_state",
    "summarize_beta_feedback",
    "summarize_rag_quality",
    "validate_command_coverage",
    "DEFAULT_BUY_REASON",
    "DEFAULT_RISK_PLAN",
    "DEFAULT_SELL_REASON",
]
