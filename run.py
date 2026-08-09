"""Validate configuration, then start the bot from the project root."""

from pathlib import Path

from bot.Config import load_startup_config


def main() -> None:
    project_root = Path(__file__).resolve().parent
    _, validation = load_startup_config(project_root)
    try:
        validation.require_valid()
    except Exception as exc:
        raise SystemExit(str(exc)) from None

    # Keep the large Discord composition module out of the preflight path.
    from bot.Main import run_bot

    run_bot()


if __name__ == "__main__":
    main()
