import os

# Translate table: newline separators become walls, everything else unchanged.
_TABLE = bytes(35 if i == 10 else i for i in range(256))


def _bidir(grid, stride, s, e):
    """Bidirectional BFS on the padded grid; returns distance or -1."""
    grid[s] = 1
    grid[e] = 2
    front_a = [s]
    front_b = [e]
    dist_a = 0
    dist_b = 0
    g = grid
    w = stride
    while front_a and front_b:
        if len(front_a) <= len(front_b):
            # Expand side A (mark 1) one level; meeting mark 2 ends it.
            # No earlier meeting means the answer is dist_a + dist_b + 1.
            nxt = []
            append = nxt.append
            for cell in front_a:
                nb = cell - 1
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    append(nb)
                elif v == 2:
                    return dist_a + dist_b + 1
                nb = cell + 1
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    append(nb)
                elif v == 2:
                    return dist_a + dist_b + 1
                nb = cell - w
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    append(nb)
                elif v == 2:
                    return dist_a + dist_b + 1
                nb = cell + w
                v = g[nb]
                if v == 46:
                    g[nb] = 1
                    append(nb)
                elif v == 2:
                    return dist_a + dist_b + 1
            front_a = nxt
            dist_a += 1
        else:
            # Expand side B (mark 2) one level; meeting mark 1 ends it.
            nxt = []
            append = nxt.append
            for cell in front_b:
                nb = cell - 1
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    append(nb)
                elif v == 1:
                    return dist_a + dist_b + 1
                nb = cell + 1
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    append(nb)
                elif v == 1:
                    return dist_a + dist_b + 1
                nb = cell - w
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    append(nb)
                elif v == 1:
                    return dist_a + dist_b + 1
                nb = cell + w
                v = g[nb]
                if v == 46:
                    g[nb] = 2
                    append(nb)
                elif v == 1:
                    return dist_a + dist_b + 1
            front_b = nxt
            dist_b += 1
    return -1


def _astar(grid, stride, s, e, budget):
    """A* with a bucket queue (f is non-decreasing along any expansion).

    Returns the distance, -1 if unreachable, or None if the expansion
    budget runs out (the caller then falls back to bidirectional BFS,
    which handles barrier-like mazes where A* explores a whole region).
    The grid is not modified.
    """
    g = grid
    w = stride
    er, ec = divmod(e, w)
    sr, sc = divmod(s, w)
    closed = bytearray(len(g))
    cur = abs(sr - er) + abs(sc - ec)
    buckets = {cur: [s]}  # packed entries: cell | g << 21
    get = buckets.get
    exp = 0
    while buckets:
        bucket = get(cur)
        if not bucket:
            if bucket is not None:
                del buckets[cur]
            if not buckets:
                break
            cur = min(buckets)
            continue
        packed = bucket.pop()
        cell = packed & 2097151
        if closed[cell]:
            continue
        exp += 1
        if exp > budget:
            return None
        if cell == e:
            return packed >> 21
        closed[cell] = 1
        ng = (packed >> 21) + 1
        r, c = divmod(cell, w)
        base = ng << 21
        nb = cell - 1
        if g[nb] != 35 and not closed[nb]:
            f = ng + abs(r - er) + abs(c - 1 - ec)
            b = get(f)
            if b is None:
                buckets[f] = [base | nb]
            else:
                b.append(base | nb)
        nb = cell + 1
        if g[nb] != 35 and not closed[nb]:
            f = ng + abs(r - er) + abs(c + 1 - ec)
            b = get(f)
            if b is None:
                buckets[f] = [base | nb]
            else:
                b.append(base | nb)
        nb = cell - w
        if g[nb] != 35 and not closed[nb]:
            f = ng + abs(r - 1 - er) + abs(c - ec)
            b = get(f)
            if b is None:
                buckets[f] = [base | nb]
            else:
                b.append(base | nb)
        nb = cell + w
        if g[nb] != 35 and not closed[nb]:
            f = ng + abs(r + 1 - er) + abs(c - ec)
            b = get(f)
            if b is None:
                buckets[f] = [base | nb]
            else:
                b.append(base | nb)
    return -1


def solve_maze(chunk):
    """Shortest S->E path length in one maze (bytes, rows joined by LF), or -1."""
    nl = chunk.find(b"\n")
    cols = len(chunk) if nl < 0 else nl
    stride = cols + 1
    s = chunk.find(b"S")
    e = chunk.find(b"E")
    walls = chunk.count(b"#")
    sr, sc = divmod(s, stride)
    er, ec = divmod(e, stride)
    manhattan = abs(sr - er) + abs(sc - ec)
    if walls == 0:
        return manhattan
    # Padded grid: a wall row above and below; each row's trailing separator
    # (the LF, translated to '#') is a wall column, so moves never wrap.
    grid = bytearray(b"#" * stride)
    grid += chunk.translate(_TABLE)
    grid += b"#" * (stride + 1)
    s += stride
    e += stride
    cells = (len(chunk) + 1) // stride * cols
    if cells >= 4000 and len(grid) < 2097152 and walls * 100 < cells * 34:
        # Open-ish maze: A* usually walks almost straight to E. The budget
        # caps the loss on barrier mazes (a wall line with one gap, E shut
        # in a rectangle), where bidirectional BFS is far better.
        if walls * 100 < cells * 6:
            budget = 8000 + 8 * manhattan
        else:
            budget = 12000 + 60 * manhattan
        ans = _astar(grid, stride, s, e, budget)
        if ans is not None:
            return ans
    return _bidir(grid, stride, s, e)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        answers = [str(solve_maze(chunk)) for chunk in data.rstrip(b"\n").split(b"\n\n")]
        with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as fh:
            fh.write(("\n".join(answers) + "\n").encode())


if __name__ == "__main__":
    main()
