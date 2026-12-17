import os
import sys

_cache = {}


def tables(n):
    t = _cache.get(n)
    if t is None:
        peers = []
        for r in range(n):
            for c in range(n):
                ps = [r * n + cc for cc in range(n) if cc != c]
                ps += [rr * n + c for rr in range(n) if rr != r]
                peers.append(tuple(ps))
        units = []
        for r in range(n):
            units.append(tuple(r * n + c for c in range(n)))
        for c in range(n):
            units.append(tuple(r * n + c for r in range(n)))
        t = (tuple(peers), tuple(units), (1 << n) - 1)
        _cache[n] = t
    return t


def propagate(masks, peers, units, full, up, down, stack, n):
    cells = len(masks)
    inq = bytearray(cells)
    for x in stack:
        inq[x] = 1
    single_done = bytearray(cells)
    dirty = bytearray(2 * n)
    if len(stack) >= cells:
        dirty = bytearray(b"\x01" * (2 * n))
    else:
        for x in stack:
            dirty[x // n] = 1
            dirty[n + x % n] = 1
    while True:
        while stack:
            x = stack.pop()
            inq[x] = 0
            m = masks[x]
            if m == 0:
                return False
            if m & (m - 1) == 0 and not single_done[x]:
                single_done[x] = 1
                for p in peers[x]:
                    pm = masks[p]
                    if pm & m:
                        nm = pm & ~m
                        if nm == 0:
                            return False
                        masks[p] = nm
                        dirty[p // n] = 1
                        dirty[n + p % n] = 1
                        if not inq[p]:
                            inq[p] = 1
                            stack.append(p)
            ups = up[x]
            if ups:
                keep = full ^ ((1 << ((m & -m).bit_length())) - 1)
                for y in ups:
                    ym = masks[y]
                    nm = ym & keep
                    if nm != ym:
                        if nm == 0:
                            return False
                        masks[y] = nm
                        dirty[y // n] = 1
                        dirty[n + y % n] = 1
                        if not inq[y]:
                            inq[y] = 1
                            stack.append(y)
            downs = down[x]
            if downs:
                keep = (1 << (m.bit_length() - 1)) - 1
                for y in downs:
                    ym = masks[y]
                    nm = ym & keep
                    if nm != ym:
                        if nm == 0:
                            return False
                        masks[y] = nm
                        dirty[y // n] = 1
                        dirty[n + y % n] = 1
                        if not inq[y]:
                            inq[y] = 1
                            stack.append(y)
        # hidden singles in units whose cells shrank since the last scan:
        # a value that fits in only one cell of a row/column goes there
        progressed = False
        for ui in range(2 * n):
            if not dirty[ui]:
                continue
            dirty[ui] = 0
            unit = units[ui]
            once = 0
            twice = 0
            for x in unit:
                m = masks[x]
                twice |= once & m
                once |= m
            if once != full:
                return False
            hidden = once & ~twice
            while hidden:
                bit = hidden & -hidden
                hidden ^= bit
                for x in unit:
                    if masks[x] & bit:
                        if masks[x] != bit:
                            masks[x] = bit
                            dirty[x // n] = 1
                            dirty[n + x % n] = 1
                            if not inq[x]:
                                inq[x] = 1
                                stack.append(x)
                            progressed = True
                        break
        if not progressed and not stack:
            return True


def search(masks, peers, units, full, up, down, n):
    best = -1
    best_count = 99
    for x, m in enumerate(masks):
        c = m.bit_count()
        if 1 < c < best_count:
            best_count = c
            best = x
            if c == 2:
                break
    if best < 0:
        return masks
    m = masks[best]
    while m:
        bit = m & -m
        m ^= bit
        trial = masks[:]
        trial[best] = bit
        if propagate(trial, peers, units, full, up, down, [best], n):
            solved = search(trial, peers, units, full, up, down, n)
            if solved is not None:
                return solved
    return None


def solve_one(nums, pos):
    n = nums[pos]
    k = nums[pos + 1]
    pos += 2
    peers, units, full = tables(n)
    cells = n * n
    masks = [full] * cells
    for x in range(cells):
        v = nums[pos + x]
        if v:
            masks[x] = 1 << (v - 1)
    pos += cells
    up = [[] for _ in range(cells)]
    down = [[] for _ in range(cells)]
    for _ in range(k):
        a = nums[pos] * n + nums[pos + 1]
        b = nums[pos + 2] * n + nums[pos + 3]
        pos += 4
        up[a].append(b)
        down[b].append(a)
    if not propagate(masks, peers, units, full, up, down, list(range(cells)), n):
        raise ValueError("unsolvable puzzle")
    solved = search(masks, peers, units, full, up, down, n)
    rows = []
    for r in range(n):
        base = r * n
        rows.append(" ".join(str(solved[base + c].bit_length()) for c in range(n)))
    return "\n".join(rows), pos


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = None
    try:
        for entry in os.listdir(in_dir):
            if entry.endswith(".in"):
                name = entry
                break
    except OSError:
        name = None
    if name is None:
        data = sys.stdin.buffer.read()
        out_path = None
    else:
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        out_path = os.path.join(out_dir, name[:-3] + ".out")
    nums = list(map(int, data.split()))
    pos = 1
    parts = []
    for _ in range(nums[0]):
        text, pos = solve_one(nums, pos)
        parts.append(text)
    out = "\n".join(parts) + "\n"
    if out_path is None:
        sys.stdout.write(out)
    else:
        os.makedirs(out_dir, exist_ok=True)
        with open(out_path, "w") as fh:
            fh.write(out)


if __name__ == "__main__":
    main()
