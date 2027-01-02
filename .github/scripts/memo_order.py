"""Assign memo order in the temporary Pages build checkout."""
from pathlib import Path
import re
import shlex
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args], text=True).splitlines()


def options(text):
    """Read optional top-level order/before/after settings from front matter only."""
    fields = {}
    for line in text.split("\n")[1:]:
        if line == "---" or line == "...":
            break
        match = re.fullmatch(r"(order|before|after):[ \t]*(.*)", line)
        if match:
            try:
                values = shlex.split(match[2], comments=True)
            except ValueError:
                continue
            if values:
                fields[match[1]] = " ".join(values)
    value = fields.get("order", "")
    order = int(value) if re.fullmatch(r"[0-9]{1,9}", value) else 0
    return order if order > 0 else None, fields.get("before"), fields.get("after")


def arrange(memos):
    """Reserve absolute slots; then place relative groups and ordinary posts."""
    # memos is already in newest-first order.
    n = len(memos)
    files = [memo[0] for memo in memos]
    ids = {path: i for i, path in enumerate(files)}
    slots = [None] * n
    placed = set()
    collisions = []
    parents = {}
    sides = {}

    def place(index, slot):
        slots[slot] = index
        placed.add(index)

    def next_free(start=0):
        return next((i for i in range(start, n) if slots[i] is None), None)

    # Absolute positions take priority; reserve all unique positions first.
    for index, (_, _, order, before, after) in enumerate(memos):
        if order is not None:
            slot = min(order, n) - 1
            if slots[slot] is None:
                place(index, slot)
            else:
                collisions.append((index, slot))
        elif before or after:
            side = "before" if before else "after"
            reference = before or after
            target = reference.removeprefix("_memo/")
            candidates = [target, target + ".md"] if not target.endswith(".md") else [target]
            parent = next((ids[entry] for entry in candidates if entry in ids), None)
            if parent is None:
                matches = [i for i, path in enumerate(files) if Path(path).name in candidates]
                if len(matches) == 1:
                    parent = matches[0]
            if parent is not None and parent != index:
                parents[index] = parent
                sides[index] = side
            else:
                print(f"Memo: ignored missing or self-referencing {side}: {files[index]} -> {reference}")

    for index, slot in collisions:
        free = next_free(slot + 1)
        if free is None:
            free = next_free()
        place(index, free)

    # Break circular chains instead of failing the entire site build.
    for index in list(parents):
        chain = []
        node = index
        while node in parents:
            if node in chain:
                for member in chain[chain.index(node):]:
                    parents.pop(member, None)
                print(f"Memo: ignored circular relative chain involving {files[node]}")
                break
            chain.append(node)
            node = parents[node]

    before_children = {}
    after_children = {}
    for child, parent in parents.items():
        related = before_children if sides[child] == "before" else after_children
        related.setdefault(parent, []).append(child)

    def group(root):
        """Return the relative group in display order, with no recursion limit."""
        result = []
        pending = [(root, False)]
        while pending:
            node, emit = pending.pop()
            if emit:
                result.append(node)
                continue
            for child in reversed(after_children.get(node, [])):
                pending.append((child, False))
            pending.append((node, True))
            for child in reversed(before_children.get(node, [])):
                pending.append((child, False))
        return result

    # Fixed positions have priority. Fit their before/after groups as closely
    # as possible into the available slots without moving other fixed posts.
    for slot, index in list(enumerate(slots)):
        if index is None:
            continue
        members = group(index)
        pivot = members.index(index)
        cursor = slot
        for child in reversed(members[:pivot]):
            free = next((i for i in range(cursor - 1, -1, -1) if slots[i] is None), None)
            if free is None:
                break
            place(child, free)
            cursor = free
        cursor = slot + 1
        for child in members[pivot + 1:]:
            free = next_free(cursor)
            if free is None:
                break
            place(child, free)
            cursor = free + 1

    # Unfixed roots retain their normal newest-first order, with their
    # relatives immediately before or after them wherever slots permit.
    for index in range(n):
        if index not in placed and index not in parents:
            for member in group(index):
                if member not in placed:
                    place(member, next_free())

    # Incompatible fixed positions can leave no room on the requested side.
    # Keep those posts visible in any remaining slots rather than fail.
    for index in range(n):
        if index not in placed:
            print(f"Memo: no free position on requested side for {files[index]}; using an available slot")
            place(index, next_free())

    return [memos[index] for index in slots]


def main():
    commits = {sha: i for i, sha in enumerate(git("rev-list", "--topo-order", "HEAD"))}
    ranked = []
    for path in Path("_memo").rglob("*.md"):
        relative = path.relative_to("_memo")
        if any(part.startswith(("_", ".")) for part in relative.parts):
            continue
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n"):
            continue
        additions = git("log", "--follow", "--diff-filter=A", "--format=%H", "--", path.as_posix())
        rank = commits.get(additions[0], len(commits)) if additions else len(commits)
        order, before, after = options(text)
        ranked.append((rank, relative.as_posix(), text, order, before, after))

    memos = [entry[1:] for entry in sorted(ranked, key=lambda item: (item[0], item[1]))]
    for order, (name, text, _, _, _) in enumerate(arrange(memos)):
        # Build-only metadata; authors never need to enter it.
        path = Path("_memo") / name
        path.write_text(text.replace("---\n", f"---\nmemo_order: {order}\n", 1), encoding="utf-8")


if __name__ == "__main__":
    main()
