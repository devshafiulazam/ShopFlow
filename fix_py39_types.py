import re
from pathlib import Path

PROJECT_DIR = Path(r"D:\ShopFlow")
EXCLUDE_DIRS = {"venv", ".venv", "__pycache__", ".git", "alembic"}

# Matches simple types like `int | None`, `str | None`, `float | None`, `bool | None`
UNION_NONE_PATTERN = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\|\s*None\b")


def update_file(file_path: Path) -> bool:
    content = file_path.read_text(encoding="utf-8")
    new_content, count = UNION_NONE_PATTERN.subn(r"Optional[\1]", content)

    if count == 0:
        return False

    if "from typing import" in new_content:
        if "Optional" not in new_content:
            new_content = re.sub(
                r"(from typing import\s+)([^\n]+)",
                lambda m: f"{m.group(1)}Optional, {m.group(2)}",
                new_content,
                count=1,
            )
    else:
        optional_import = "from typing import Optional\n"
        if "from __future__ import annotations" in new_content:
            new_content = new_content.replace(
                "from __future__ import annotations\n",
                f"from __future__ import annotations\n{optional_import}",
                1,
            )
        else:
            new_content = optional_import + new_content

    file_path.write_text(new_content, encoding="utf-8")
    print(f"Updated ({count} replacement(s)): {file_path}")
    return True


def main() -> None:
    updated_files = 0
    for py_file in PROJECT_DIR.rglob("*.py"):
        if any(part in EXCLUDE_DIRS for part in py_file.parts):
            continue
        if py_file.name == "fix_py39_types.py":
            continue
        if update_file(py_file):
            updated_files += 1

    print(f"\nDone. Total files updated: {updated_files}")


if __name__ == "__main__":
    main()