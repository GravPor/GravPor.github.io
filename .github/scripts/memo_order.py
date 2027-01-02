"""Assign memo order from Git history in the temporary Pages build checkout."""
from pathlib import Path
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args], text=True).splitlines()


# Topological order puts descendants before their ancestors, even if clocks differ.
commits = {sha: i for i, sha in enumerate(git("rev-list", "--topo-order", "HEAD"))}
memos = []
for path in Path("_memo").rglob("*.md"):
    if any(part.startswith(("_", ".")) for part in path.relative_to("_memo").parts):
        continue
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        continue
    additions = git("log", "--follow", "--diff-filter=A", "--format=%H", "--", path.as_posix())
    rank = commits[additions[0]] if additions else len(commits)
    memos.append((rank, path, text))

for order, (_, path, text) in enumerate(sorted(memos, key=lambda item: (item[0], item[1].as_posix()))):
    # This metadata exists only during the build; authors never enter it.
    path.write_text(text.replace("---\n", f"---\nmemo_order: {order}\n", 1), encoding="utf-8")
