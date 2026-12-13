"""Diagnose a known periodic tiling: assign BFS levels (8-adjacency) from a centre tile and report, per level j,
whether the patch of levels <= j has holes and how many tiles violate the layering rules."""
import sys
from poly import dec, orientations, halo, holes
from tiler import torus_tiles


def unfold(shape, m, R=4):
    t = torus_tiles(shape, m)
    a, b, c = t["lattice"]
    ors = orientations(shape)
    tiles = []
    for oi, tx, ty in t["tiles"]:
        for i in range(-R, R + 1):
            for j in range(-R, R + 1):
                dx, dy = tx + i * a + j * b, ty + j * c
                tiles.append(tuple(sorted((x + dx, y + dy) for x, y in ors[oi])))
    return tiles


def levels(tiles, kmax):
    owner = {}
    for ti, T in enumerate(tiles):
        for cc in T:
            owner[cc] = ti
    # centre tile: the one covering (0,0)
    c0 = owner[(0, 0)]
    lev = {c0: 0}
    frontier = [c0]
    for L in range(1, kmax + 1):
        nxt = []
        for ti in frontier:
            for h in halo(tiles[ti]):
                tj = owner.get(h)
                if tj is not None and tj not in lev:
                    lev[tj] = L
                    nxt.append(tj)
        frontier = nxt
    return lev


if __name__ == "__main__":
    s = dec(sys.argv[1])
    m = int(sys.argv[2])
    tiles = unfold(s, m)
    lev = levels(tiles, 6)
    for j in range(1, 6):
        patch = [cc for ti, L in lev.items() if L <= j for cc in tiles[ti]]
        print("level", j, "tiles", sum(1 for L in lev.values() if L == j), "patch holes", len(holes(patch)))
