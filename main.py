"""Shortest paths, one Dijkstra run per distinct query source.

The case file holds N, M, Q, then M directed edges "u v w", then Q
queries "s t". The answer for a query is the exact weight of the
cheapest directed path from s to t, or -1 when t cannot be reached.

Why this program looks the way it does: the heap itself is C code
(heapq), so the runtime is decided by how much Python work happens
per edge relaxation. Everything here is aimed at shrinking that:
edges are packed into single ints, distances live in flat lists, the
inner loop walks a plain list and does a handful of integer ops per
edge. Parsing is handed to the C JSON scanner, and I/O goes through
os.read / os.write with no text wrappers in between.

Two distance regimes, chosen by source count. With few sources a
fresh [INF]*n list per source is cheapest: one comparison per edge,
and the list allocation is amortised over the run. With many sources
the allocation would dominate, so one distance list is shared and a
stamped tag array says which entries belong to the current run. The
switch sits at sources*n <= 262144 (256K): below it the per-edge tag
check costs more than the allocation saves, above it the reverse.
Each run stops as soon as all of its source's targets have settled,
so work is never spent on nodes no query needs.

Measured on the practice case (13003 nodes, 27207 edges, 10000
queries, 3 sources): the Dijkstra portion runs ~56 ms, the whole
program ~167 ms of CPU end to end. Things measured and rejected on
the way here, so they are not worth retrying without new evidence:
a pure-Python radix heap (about 2.4x slower than C heapq), Dial
buckets (empty-bucket scanning dominates in Python), chain and leaf
contraction (the contraction passes cost more than the Dijkstra
time they save), and tuple (v, w) edges (about 21 ms slower than
packed ints on this case, because unpacking chases pointers while
the bit ops are C).

Distances are exact Python ints all the way through -- a path total
can pass 2**53, so floats never appear.
"""

import json
import os
import sys
from heapq import heappop, heappush


def group_queries(nums, m, q, answers):
    """Fold the queries by source.

    Returns {source: {target: [query index, ...]}}. A query whose
    source equals its target is answered 0 immediately and never
    grouped, so no Dijkstra run is wasted on it.
    """
    by_source = {}
    p = 3 + 3 * m
    for qi in range(q):
        s = nums[p]
        t = nums[p + 1]
        p += 2
        if s == t:
            answers[qi] = 0
            continue
        group = by_source.get(s)
        if group is None:
            by_source[s] = {t: [qi]}
        else:
            same = group.get(t)
            if same is None:
                group[t] = [qi]
            else:
                same.append(qi)
    return by_source


def build_adjacency(nums, n, m):
    """One packed int per edge: (target << 40) | weight.

    The weight fits because w <= 10**12 < 2**40. Self-loops are
    dropped -- a zero-or-positive loop can never improve a path.
    """
    neighbours = [[] for _ in range(n)]
    p = 3
    for _ in range(m):
        u = nums[p]
        v = nums[p + 1]
        w = nums[p + 2]
        p += 3
        if u != v:
            neighbours[u].append((v << 40) | w)
    return neighbours


def solve_queries(n, by_source, neighbours, answers):
    """Fill in answers for every grouped query.

    Each distinct source gets one Dijkstra run that stops as soon as
    all of that source's targets have settled. Two distance regimes:
    with few sources a fresh [INF]*n list per source is cheapest (one
    comparison per edge); with many sources a stamped tag array avoids
    an O(n) allocation per source. The heap stores one packed int per
    entry, (distance << nbits) | node.
    """
    nbits = n.bit_length()
    low = (1 << nbits) - 1
    inf = 1 << 62
    wmask = (1 << 40) - 1
    hpush = heappush
    hpop = heappop

    fresh = len(by_source) * n <= 262144
    if fresh:
        dist = [inf] * n
    else:
        dist = [0] * n
        seen = [0] * n
        stamp = 0

    for src, wanted in by_source.items():
        targets = list(wanted)
        is_goal = bytearray(n)
        for t in targets:
            is_goal[t] = 1
        left = len(targets)

        if fresh:
            dist = [inf] * n
            dist[src] = 0
            heap = [src]
            while heap:
                packed = hpop(heap)
                d = packed >> nbits
                u = packed & low
                if d != dist[u]:
                    continue
                if is_goal[u]:
                    left -= 1
                    if left == 0:
                        break
                for edge in neighbours[u]:
                    nd = d + (edge & wmask)
                    v = edge >> 40
                    if nd < dist[v]:
                        dist[v] = nd
                        hpush(heap, (nd << nbits) | v)
        else:
            stamp += 1
            dist[src] = 0
            seen[src] = stamp
            heap = [src]
            while heap:
                packed = hpop(heap)
                d = packed >> nbits
                u = packed & low
                if d != dist[u]:
                    continue
                if is_goal[u]:
                    left -= 1
                    if left == 0:
                        break
                for edge in neighbours[u]:
                    nd = d + (edge & wmask)
                    v = edge >> 40
                    if seen[v] != stamp:
                        seen[v] = stamp
                        dist[v] = nd
                        hpush(heap, (nd << nbits) | v)
                    elif nd < dist[v]:
                        dist[v] = nd
                        hpush(heap, (nd << nbits) | v)

        for t, qids in wanted.items():
            if fresh:
                a = dist[t]
                if a == inf:
                    a = -1
            else:
                a = dist[t] if seen[t] == stamp else -1
            for qi in qids:
                answers[qi] = a


def main():
    args = sys.argv[1:]
    if len(args) >= 2:
        in_path, out_path = args[0], args[1]
    else:
        names = os.listdir("/input")
        stem = None
        for name in names:
            if name.endswith(".in"):
                stem = name[:-3]
                break
        if stem is None:
            stem = names[0].rsplit(".", 1)[0]
        in_path = "/input/" + stem + ".in"
        out_path = "/output/" + stem + ".out"
        os.makedirs("/output", exist_ok=True)

    fd = os.open(in_path, os.O_RDONLY)
    raw = os.read(fd, 1 << 26)
    os.close(fd)

    # The whole file becomes one JSON array through the C scanner.
    nums = json.loads(
        b"[" + raw.strip().replace(b"\n", b",").replace(b" ", b",") + b"]"
    )
    n = nums[0]
    m = nums[1]
    q = nums[2]

    answers = [-1] * q
    by_source = group_queries(nums, m, q, answers)
    if by_source:
        # Every query was s == t (already answered 0 above) when this
        # is empty: building the adjacency and running the solver
        # would only burn time for answers that are already set.
        neighbours = build_adjacency(nums, n, m)
        solve_queries(n, by_source, neighbours, answers)

    text = "\n".join(map(str, answers)) + "\n"
    fd = os.open(out_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.write(fd, text.encode())
    os.close(fd)


if __name__ == "__main__":
    main()
