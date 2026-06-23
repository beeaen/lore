"""Verify staleness detection: modify/delete an indexed file and confirm signals fire."""

import os
import pathlib
import sys
import tempfile

os.environ["LORE_HOME"] = tempfile.mkdtemp(prefix="lore-stale-")
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lore_mcp import core  # noqa: E402

proj = tempfile.mkdtemp(prefix="lore-proj-")
f = pathlib.Path(proj) / "a.py"
f.write_text("def foo():\n    pass\n")

print(core.do_index(proj))

# Bump mtime to simulate an edit after indexing.
st = f.stat()
os.utime(f, (st.st_atime + 10, st.st_mtime + 10))

print("\n--- map after editing a.py (expect STALE: 1 changed) ---")
out_map = core.do_map(proj)
print(out_map)
assert "STALE" in out_map and "1 changed" in out_map, "map should flag the changed file"

print("\n--- find foo after edit (expect [stale]) ---")
out_find = core.do_find("foo", proj)
print(out_find)
assert "[stale" in out_find, "find should mark the stale result"

# Delete the file: index still references it -> should count as removed.
f.unlink()
print("\n--- map after deleting a.py (expect 1 removed) ---")
out_del = core.do_map(proj)
print(out_del)
assert "1 removed" in out_del, "map should flag the removed file"

print("\nSTALE TESTS OK")
