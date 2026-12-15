"""Polyominoes: free enumeration (holeless), symmetries, halo, holes.

A shape is a tuple of (x, y) cells, normalized (min x = min y = 0) and sorted.
Halo follows Kaplan 2022 for polyominoes: cells outside S that are 8-adjacent to S.
"""
import os
import sys

GRID = os.environ.get("HEESCH_GRID", "omino")  # "omino" (squares) or "hex" (hexagons, axial coordinates)
if GRID == "hex":
    # Axial coordinates (q, r): centre q*(1, 0) + r*(1/2, sqrt(3)/2). Cells sharing a vertex share an edge, so the
    # adjacency used for connectivity/holes (N4) and the halo (N8) are both the 6 hex neighbours.
    N4 = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1))
    N8 = N4
    _R = [lambda x, y: (x, y)]
    for _ in range(5):
        _R.append((lambda f: (lambda x, y: (lambda a, b: (-b, a + b))(*f(x, y))))(_R[-1]))
    SYMS = tuple(_R) + tuple((lambda f: (lambda x, y: f(y, x)))(f) for f in _R)
else:
    N4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    N8 = N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1))
    SYMS = (lambda x, y: (x, y), lambda x, y: (-y, x), lambda x, y: (-x, -y), lambda x, y: (y, -x),
            lambda x, y: (-x, y), lambda x, y: (y, x), lambda x, y: (x, -y), lambda x, y: (-y, -x))
PREFIX = "" if GRID == "omino" else GRID + "_"


def norm(cells):
    mx = min(c[0] for c in cells)
    my = min(c[1] for c in cells)
    return tuple(sorted((x - mx, y - my) for x, y in cells))


def orientations(shape):
    """Distinct normalized images under the 8 symmetries of the square."""
    out = []
    for f in SYMS:
        t = norm([f(x, y) for x, y in shape])
        if t not in out:
            out.append(t)
    return out


def canon(cells):
    return min(norm([f(x, y) for x, y in cells]) for f in SYMS)


def halo(cells):
    s = set(cells)
    return sorted({(x + dx, y + dy) for x, y in cells for dx, dy in N8} - s)


def holes(covered):
    """Cells not in `covered` that are enclosed (not 4-connected to the outside)."""
    s = set(covered)
    xs = [c[0] for c in s]
    ys = [c[1] for c in s]
    x0, x1, y0, y1 = min(xs) - 1, max(xs) + 1, min(ys) - 1, max(ys) + 1
    seen = {(x0, y0)}
    st = [(x0, y0)]
    while st:
        x, y = st.pop()
        for dx, dy in N4:
            p = (x + dx, y + dy)
            if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and p not in s and p not in seen:
                seen.add(p)
                st.append(p)
    return [(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) if (x, y) not in s and (x, y) not in seen]


def enumerate_free(nmax, keep_holes=False):
    """Yield (n, list of canonical free n-ominoes) for n = 1..nmax (holeless unless keep_holes).
    Grows from all free (n-1)-ominoes including holed ones (a holeless shape can have a holed parent)."""
    level = [((0, 0),)]
    yield 1, list(level)
    for n in range(2, nmax + 1):
        nxt = set()
        for sh in level:
            s = set(sh)
            for x, y in sh:
                for dx, dy in N4:
                    p = (x + dx, y + dy)
                    if p not in s:
                        nxt.add(canon(sh + (p,)))
        level = sorted(nxt)
        yield n, (level if keep_holes else [sh for sh in level if not holes(sh)])


def load(n):
    """Load cached holeless free n-ominoes (results/polys/n{n}.txt), creating the cache if needed."""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = os.path.join(root, "results/polys/%sn%d.txt" % (PREFIX, n))
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        for m, shapes in enumerate_free(n):
            q = os.path.join(root, "results/polys/%sn%d.txt" % (PREFIX, m))
            if not os.path.exists(q):
                with open(q + ".tmp", "w") as f:
                    for sh in shapes:
                        f.write(enc(sh) + "\n")
                os.replace(q + ".tmp", q)
    return [dec(l) for l in open(p).read().split()]


def enc(sh):
    return ";".join("%d,%d" % c for c in sh)


def dec(s):
    return tuple(tuple(int(v) for v in c.split(",")) for c in s.split(";"))


if __name__ == "__main__":
    # sanity: OEIS A000104 (free polyominoes without holes): 1,1,2,5,12,35,107,363,1248,4460,16094,58937
    for n, shapes in enumerate_free(int(sys.argv[1]) if len(sys.argv) > 1 else 10):
        print(n, len(shapes))
