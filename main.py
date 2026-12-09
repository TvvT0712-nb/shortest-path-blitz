"""Shortest Path Blitz R3 -- single-source shortest path, file I/O only.

Reads one case from /input/<id>.in (or argv[1]), writes answers to
/output/<id>.out (or argv[2]). Never reads stdin, never prints.

Root cause of the gap to the leaders: in pure Python the hot loop's
per-edge operation count decides everything, because C heapq already
does the heap work in C and every Python-level op per edge costs ~ms
across ~150k relaxations. So this version minimises Python ops per edge:
- Fast I/O: os.read/os.write, no buffered text wrappers.
- Fast parse: JSON C scanner (top entries call it "_json C Scanner").
- Packed-edge adjacency: edges stored as single ints ((v << 40) | w) in
  a list-of-lists; the hot loop iterates the list directly (C-level).
  Measured: packed-int beats tuple unpacking by ~21ms on p1 Dijkstra
  (59ms vs 80ms) -- the bit ops are C, tuple unpacking chases pointers.
- Packed-key heap: one int (dist << SHIFT | node) per entry.
- Fresh [INF]*N distance list when few sources (one comparison per
  edge); stamped tag array only when many sources (avoids O(N) alloc
  per source). Threshold len(sources)*n <= 262144. Measured on p1
  (3 sources): fresh 59ms vs tag 66ms -- the tag check per edge costs
  ~7ms when sources are few.
- Per-source early stop once its targets settle; exact Python ints
  throughout (answers pass 2**53); no floats anywhere.

Dead ends, measured locally (do not retry without new evidence):
- Radix heap (pure Python): 164ms vs heapq 68ms -- C heapq beats any
  pure-Python heap. Dead.
- Chain/leaf contraction: 1-pass costs ~70ms, saves ~42ms -- net loss.
  Fixpoint worse (332ms). Dead.
- Relaxation-time chain jumping: correct but 65ms vs 62ms -- extra
  array lookups cost more than saved heap work. Dead.
- Dial buckets: slower than heap on BOTH synthetic small-weight tests
  (many sources: 3546 vs 3400ms; few sources: 104 vs 89ms) -- empty
  bucket scanning dominates in Python. Dead.
- Tuple (v, w) edges: 80ms vs packed 59ms. Dead.
- Local CPU time is noisy on this shared VM; the platform ranking is
  the real measurement, per the user's 2026-12-06 rule.
"""

import json
import os
import sys
from heapq import heappop, heappush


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

    fd = os.open(in_path, os.O_RDONLY)
    data = os.read(fd, 1 << 26)
    os.close(fd)
    # Fast parse: JSON C scanner (top entries call it "_json C Scanner").
    d = data.strip()
    nums = json.loads(b'[' + d.replace(b'\n', b',').replace(b' ', b',') + b']')
    n = nums[0]
    m = nums[1]
    q = nums[2]

    # ---- group queries by source ----
    ans = [-1] * q
    by_src = {}
    idx = 3 + 3 * m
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

    # ---- packed-edge adjacency: one pass, list-of-lists ----
    # edge = (v << 40) | w ; w <= 10**12 < 2**40. Self-loops dropped.
    adj = [[] for _ in range(n)]
    idx = 3
    for _ in range(m):
        u = nums[idx]
        v = nums[idx + 1]
        w = nums[idx + 2]
        idx += 3
        if u != v:
            adj[u].append((v << 40) | w)

    # ---- per-source search ----
    shift = n.bit_length()
    mask = (1 << shift) - 1
    INF = 1 << 62
    WMASK = (1 << 40) - 1
    push = heappush
    pop = heappop
    # Fresh distance list when few sources (cheapest per edge); stamped
    # tag array only when many sources (avoids O(N) alloc per source).
    fresh = len(by_src) * n <= 262144
    if fresh:
        dist = [INF] * n
    else:
        dist = [0] * n
        tag = [0] * n
        run = 0

    for src, need in by_src.items():
        targets = list(need)
        is_target = bytearray(n)
        for t in targets:
            is_target[t] = 1
        remaining = len(targets)
        if fresh:
            dist = [INF] * n
            dist[src] = 0
            heap = [src]  # dist 0 packed: (0 << shift) | src
            while heap:
                entry = pop(heap)
                d = entry >> shift
                u = entry & mask
                if d != dist[u]:
                    continue
                if is_target[u]:
                    remaining -= 1
                    if remaining == 0:
                        break
                for edge in adj[u]:
                    nd = d + (edge & WMASK)
                    v = edge >> 40
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << shift) | v)
        else:
            run += 1
            dist[src] = 0
            tag[src] = run
            heap = [src]
            while heap:
                entry = pop(heap)
                d = entry >> shift
                u = entry & mask
                if d != dist[u]:
                    continue
                if is_target[u]:
                    remaining -= 1
                    if remaining == 0:
                        break
                for edge in adj[u]:
                    nd = d + (edge & WMASK)
                    v = edge >> 40
                    if tag[v] != run:
                        tag[v] = run
                        dist[v] = nd
                        push(heap, (nd << shift) | v)
                    elif nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << shift) | v)

        for t, qlist in need.items():
            if fresh:
                a = dist[t]
                if a == INF:
                    a = -1
            else:
                a = dist[t] if tag[t] == run else -1
            for qi in qlist:
                ans[qi] = a

    out = "\n".join(map(str, ans)) + "\n"
    fd = os.open(out_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    os.write(fd, out.encode())
    os.close(fd)


if __name__ == "__main__":
    main()
