"""Shortest Path Blitz -- single-source shortest path, file I/O only.

Reads one case from /input/<id>.in (or argv[1]), writes answers to
/output/<id>.out (or argv[2]). Never reads stdin, never prints.

Method: one heapq Dijkstra per distinct query source, early-stop once
that source's distinct targets are all settled; repeated (s,t) pairs
answered from a cache. Exact Python ints throughout (answers pass 2**53);
no floats anywhere. Per-source state uses version-stamped arrays, so a
many-source case never pays O(N) setup per source.
"""

import os
import sys
from heapq import heappop, heappush


def _dijkstra(adj, src, need, ans, dist, disc, done, stamp):
    """Run Dijkstra from src; need maps target -> [answer indices].

    Fills ans for every target in need that is reachable, then returns.
    dist/disc/done are scratch arrays shared across sources; stamp marks
    this source's run (disc = discovered, done = settled).
    """
    heap = [(0, src)]
    dist[src] = 0
    disc[src] = stamp
    remaining = len(need)
    while heap:
        d, u = heappop(heap)
        if done[u] == stamp:
            continue
        done[u] = stamp
        hit = need.get(u)
        if hit is not None:
            for qi in hit:
                ans[qi] = d
            remaining -= 1
            if remaining == 0:
                return
        for v, w in adj[u]:
            nd = d + w
            if disc[v] != stamp or nd < dist[v]:
                dist[v] = nd
                disc[v] = stamp
                heappush(heap, (nd, v))


def main():
    argv = sys.argv[1:]
    if len(argv) >= 2:
        in_path, out_path = argv[0], argv[1]
    else:
        names = os.listdir("/input")
        in_name = None
        for name in names:
            if name.endswith(".in"):
                in_name = name
                break
        if in_name is None:
            in_name = names[0]
        in_path = "/input/" + in_name
        out_path = "/output/" + in_name[:-3] + ".out"
        os.makedirs("/output", exist_ok=True)

    nums = list(map(int, open(in_path, "rb").read().split()))
    n = nums[0]
    m = nums[1]
    q = nums[2]

    adj = [[] for _ in range(n)]
    idx = 3
    eit = iter(nums[3:3 + 3 * m])
    for u, v, w in zip(eit, eit, eit):
        if u != v:  # self-loop can never improve a distance (w >= 0)
            adj[u].append((v, w))
    idx = 3 + 3 * m

    ans = [-1] * q
    # Group queries by source; within a source, by target (repeat cache).
    by_src = {}
    for qi in range(q):
        s = nums[idx]
        t = nums[idx + 1]
        idx += 2
        if s == t:
            ans[qi] = 0
        else:
            need = by_src.get(s)
            if need is None:
                by_src[s] = {t: [qi]}
            else:
                lst = need.get(t)
                if lst is None:
                    need[t] = [qi]
                else:
                    lst.append(qi)

    dist = [0] * n
    disc = [0] * n
    done = [0] * n
    stamp = 0
    for src, need in by_src.items():
        stamp += 1
        _dijkstra(adj, src, need, ans, dist, disc, done, stamp)

    with open(out_path, "w") as f:
        f.write("\n".join(map(str, ans)))
        f.write("\n")


if __name__ == "__main__":
    main()
