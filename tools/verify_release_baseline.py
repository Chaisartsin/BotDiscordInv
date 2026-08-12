"""Verify the Priority 25 trustworthy release baseline.

Checks that do not start Discord, call the AI provider, or mutate learner data.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = PROJECT_ROOT / "requirements.txt"
LOCKFILE = PROJECT_ROOT / "requirements.lock"
SCHEMA_DOC = PROJECT_ROOT / "docs" / "DATABASE_SCHEMA.md"
USER_DATA = PROJECT_ROOT / "bot" / "User_Data.py"
OBSOLETE_PATHS = (
    PROJECT_ROOT / "bot" / "Main.py.pre_extract_backup",
    PROJECT_ROOT / "tools" / "_extract_main_ui.py",
    PROJECT_ROOT / "tools" / "_fix_extracted_imports.py",
    PROJECT_ROOT / "tools" / "_patch_extracted_bindings.py",
)


def _parse_pins(path: Path) -> dict[str, str]:
    pins: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "==" not in line:
            continue
        name, version = line.split("==", 1)
        key = name.strip().lower().replace("_", "-")
        pins[key] = version.strip()
    return pins


def _normalize_name(name: str) -> str:
    return name.lower().replace("_", "-").replace(".", "-")


def main() -> int:
    findings: list[str] = []

    if not REQUIREMENTS.exists():
        findings.append("ERROR requirements.txt is missing.")
    if not LOCKFILE.exists():
        findings.append("ERROR requirements.lock is missing.")
    else:
        direct = _parse_pins(REQUIREMENTS)
        locked = {_normalize_name(k): v for k, v in _parse_pins(LOCKFILE).items()}
        # Also keep dotted forms for discord.py.
        locked.update(_parse_pins(LOCKFILE))
        for name, version in sorted(direct.items()):
            candidates = {name, _normalize_name(name), name.replace(".", "-")}
            matched = next((candidate for candidate in candidates if candidate in locked), None)
            if matched is None:
                findings.append(f"ERROR lockfile missing direct pin: {name}=={version}")
            elif locked[matched] != version:
                findings.append(
                    f"ERROR lockfile mismatch for {name}: "
                    f"requirements.txt={version} lock={locked[matched]}"
                )
        if len(_parse_pins(LOCKFILE)) < 20:
            findings.append("ERROR requirements.lock looks incomplete.")

    schema_match = re.search(
        r"DATABASE_SCHEMA_VERSION\s*=\s*(\d+)",
        USER_DATA.read_text(encoding="utf-8"),
    )
    if schema_match is None:
        findings.append("ERROR DATABASE_SCHEMA_VERSION missing from User_Data.py.")
        schema_version = None
    else:
        schema_version = int(schema_match.group(1))

    if not SCHEMA_DOC.exists():
        findings.append("ERROR docs/DATABASE_SCHEMA.md is missing.")
    elif schema_version is not None:
        doc = SCHEMA_DOC.read_text(encoding="utf-8")
        if f"Current schema version: **{schema_version}**" not in doc:
            findings.append(
                f"ERROR DATABASE_SCHEMA.md does not record schema version {schema_version}."
            )
        if "schema_migrations" not in doc:
            findings.append("ERROR DATABASE_SCHEMA.md does not document schema_migrations.")

    for obsolete in OBSOLETE_PATHS:
        if obsolete.exists():
            findings.append(f"ERROR obsolete path still present: {obsolete.relative_to(PROJECT_ROOT)}")

    if not (PROJECT_ROOT / ".github" / "workflows" / "ci.yml").exists():
        findings.append("ERROR .github/workflows/ci.yml is missing.")

    print("Priority 25 release baseline verification")
    if findings:
        for item in findings:
            print(f"  {item}")
        return 1
    print(f"  requirements.lock covers {len(_parse_pins(REQUIREMENTS))} direct pins")
    print(f"  schema version documented: {schema_version}")
    print("  obsolete extract artifacts absent")
    print("  CI workflow present")
    print("  No baseline errors found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
