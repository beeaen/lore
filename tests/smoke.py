"""Stdlib-only smoke test: index this package's own src/ and exercise every op."""

import os
import pathlib
import sys
import tempfile

# Isolate the DB so the test never touches the real ~/.lore store.
os.environ["LORE_HOME"] = tempfile.mkdtemp(prefix="lore-smoke-")

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lore_mcp import core  # noqa: E402

target = str(ROOT / "src")


def section(title):
    print(f"\n===== {title} =====")


section("lore_index")
print(core.do_index(target))

section("lore_map")
print(core.do_map(target))

section("lore_find 'Store'")
print(core.do_find("Store", target))

section("lore_outline store.py")
print(core.do_outline("store.py", target))

section("lore_remember + lore_recall")
print(core.do_remember("Search uses LIKE rather than FTS5 for portability.", ["design"], target))
print(core.do_recall("FTS", target))
