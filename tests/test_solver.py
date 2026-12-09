"""Tests for shortest-path-blitz main.py (written BEFORE main.py, TDD).

Run: python3 tests/test_solver.py
Each case: build input text, run main.py with argv [infile, outfile],
compare against expected answers (hand-computed or a naive oracle).
"""
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = os.path.join(ROOT, "main.py")
PY = sys.executable

FAILURES = []


def run_case(n, edges, queries):
    """edges: list of (u,v,w); queries: list of (s,t). Returns list of ints."""
    lines = [f"{n} {len(edges)} {len(queries)}"]
    lines += [f"{u} {v} {w}" for u, v, w in edges]
    lines += [f"{s} {t}" for s, t in queries]
    data = "\n".join(lines) + "\n"
    with tempfile.TemporaryDirectory() as d:
        inp = os.path.join(d, "case.in")
        out = os.path.join(d, "case.out")
        with open(inp, "w") as f:
            f.write(data)
        r = subprocess.run([PY, MAIN, inp, out], capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, f"main.py exited {r.returncode}: {r.stderr[:2000]}"
        assert r.stdout == "", f"main.py must not print to stdout, got: {r.stdout[:200]}"
        with open(out) as f:
            got = [int(x) for x in f.read().split()]
        assert len(got) == len(queries), f"expected {len(queries)} answers, got {len(got)}"
        return got


def check(name, n, edges, queries, expected):
    got = run_case(n, edges, queries)
    if got != expected:
        FAILURES.append(name)
        print(f"FAIL {name}\n  expected {expected}\n  got      {got}")
    else:
        print(f"ok   {name}")


def oracle(n, edges, queries):
    """Naive O(N^2) Dijkstra per source (no heap) -- independent implementation."""
    adj = [[] for _ in range(n)]
    for u, v, w in edges:
        if u != v:
            adj[u].append((v, w))
    INF = float("inf")
    out = []
    for s, t in queries:
        if s == t:
            out.append(0)
            continue
        dist = [INF] * n
        done = [False] * n
        dist[s] = 0
        for _ in range(n):
            u, best = -1, INF
            for i in range(n):
                if not done[i] and dist[i] < best:
                    best, u = dist[i], i
            if u < 0:
                break
            done[u] = True
            if u == t:
                break
            for v, w in adj[u]:
                nd = dist[u] + w
                if nd < dist[v]:
                    dist[v] = nd
        out.append(-1 if dist[t] == INF else dist[t])
    return out


def check_oracle(name, n, edges, queries):
    check(name, n, edges, queries, oracle(n, edges, queries))


def main():
    # --- hand-computed edge cases ---
    check("single-node-s=t", 1, [], [(0, 0)], [0])
    check("single-node-self-loop", 1, [(0, 0, 5)], [(0, 0)], [0])
    check("one-way-edge", 2, [(0, 1, 7)], [(0, 1), (1, 0), (0, 0), (1, 1)], [7, -1, 0, 0])
    check("parallel-lightest-first", 2, [(0, 1, 2), (0, 1, 9), (0, 1, 5)], [(0, 1)], [2])
    check("parallel-lightest-middle", 2, [(0, 1, 9), (0, 1, 2), (0, 1, 5)], [(0, 1)], [2])
    check("parallel-lightest-last", 2, [(0, 1, 9), (0, 1, 5), (0, 1, 2)], [(0, 1)], [2])
    check("zero-weight-edge", 3, [(0, 1, 0), (1, 2, 4)], [(0, 2), (0, 1)], [4, 0])
    check("zero-weight-cycle", 4, [(0, 1, 0), (1, 2, 0), (2, 1, 0), (2, 3, 6)],
          [(0, 3), (1, 3), (2, 1)], [6, 6, 0])
    check("longer-path-lighter", 4, [(0, 1, 1), (1, 3, 100), (0, 2, 1), (2, 3, 1)],
          [(0, 3)], [2])
    check("lightest-first-trap", 4, [(0, 1, 1), (0, 2, 2), (1, 3, 100), (2, 3, 2)],
          [(0, 3)], [4])
    check("first-reached-heavier", 5,
          [(0, 1, 10), (0, 2, 1), (2, 1, 1), (1, 3, 1), (2, 3, 50)],
          [(0, 3), (0, 1)], [3, 2])
    check("answers-1e9-plus-1", 3, [(0, 1, 10**9), (1, 2, 1)], [(0, 2)], [10**9 + 1])
    check("answers-2^31", 3, [(0, 1, 2**31 - 1), (1, 2, 1)], [(0, 2)], [2**31])
    check("answers-2e13", 3, [(0, 1, 10**13), (1, 2, 10**13)], [(0, 2)], [2 * 10**13])
    check("answers-past-2^53", 3, [(0, 1, 10**15), (1, 2, 9 * 10**15)], [(0, 2)], [10**16])
    check("source-no-out-edge", 3, [(1, 2, 5)], [(0, 1), (0, 2), (1, 2)], [-1, -1, 5])
    check("one-target-three-sources", 4,
          [(0, 3, 5), (1, 3, 2), (2, 3, 9)], [(0, 3), (1, 3), (2, 3)], [5, 2, 9])
    check("chain-against-id-order", 6,
          [(5, 4, 1), (4, 3, 1), (3, 2, 1), (2, 1, 1), (1, 0, 1)],
          [(5, 0), (5, 3), (0, 5)], [5, 2, -1])
    check("no-edges-many-queries", 5, [], [(0, 0), (0, 1), (2, 2), (4, 3), (1, 1)],
          [0, -1, 0, -1, 0])
    check("repeated-pairs", 3, [(0, 1, 3), (1, 2, 4)],
          [(0, 2)] * 5 + [(0, 1)] * 3, [7] * 5 + [3] * 3)
    check("zero-weight-chain", 5, [(0, 1, 0), (1, 2, 0), (2, 3, 0), (3, 4, 0)],
          [(0, 4), (4, 0)], [0, -1])
    check("huge-weight-single-edge", 2, [(0, 1, 10**12)], [(0, 1)], [10**12])

    # --- kit examples ---
    kit = os.path.join(os.path.dirname(ROOT), "makefun", "shortest-path-blitz-kit")
    ex_in = os.path.join(kit, "examples", "input")
    ex_ref = os.path.join(kit, "examples", "reference")
    if os.path.isdir(ex_in):
        for cid in ("ex1-brief", "ex2-edges", "ex3-single", "p1-practice"):
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, "o.out")
                r = subprocess.run([PY, MAIN, os.path.join(ex_in, cid + ".in"), out],
                                   capture_output=True, text=True, timeout=120)
                assert r.returncode == 0, f"{cid}: exit {r.returncode}: {r.stderr[:1000]}"
                got = open(out).read().split()
                want = open(os.path.join(ex_ref, cid + ".out")).read().split()
                if got != want:
                    FAILURES.append("kit-" + cid)
                    print(f"FAIL kit-{cid}: {len(got)} vs {len(want)} lines, "
                          f"first diff at {[i for i in range(min(len(got), len(want))) if got[i] != want[i]][:5]}")
                else:
                    print(f"ok   kit-{cid} ({len(want)} answers)")

    # --- randomized oracle tests ---
    rng = random.Random(20261209)
    for trial in range(30):
        n = rng.randint(1, 40)
        m = rng.randint(0, 120)
        edges = []
        for _ in range(m):
            u = rng.randrange(n)
            v = rng.randrange(n)
            w = rng.choice([0, 0, 1, 2, 3, 10, 10**9, 10**12, rng.randint(0, 100)])
            edges.append((u, v, w))
        q = rng.randint(1, 60)
        queries = [(rng.randrange(n), rng.randrange(n)) for _ in range(q)]
        check_oracle(f"random-oracle-{trial}", n, edges, queries)

    # --- deterministic stress at hidden-test scale (correctness vs oracle on samples) ---
    # long chain, 20k nodes, huge weights, 3 sources
    n = 20000
    edges = [(i, i + 1, 10**11 + i) for i in range(n - 1)]
    queries = [(0, n - 1), (0, 100), (10000, n - 1), (n - 1, 0), (5000, 5000)]
    expected = [sum(10**11 + i for i in range(n - 1)),
                sum(10**11 + i for i in range(100)),
                sum(10**11 + i for i in range(10000, n - 1)), -1, 0]
    check("chain-20k-huge-weights", n, edges, queries, expected)

    # fan-out hub
    n = 21000
    edges = [(0, i, i) for i in range(1, 15001)]
    edges += [(i, i + 1, 7) for i in range(1, 20000)]
    queries = [(0, 15000), (0, 1), (0, 20000), (1, 20000)]
    expected = [15000, 1, 15000 + 7 * 5000, 7 * 19999]
    check("fan-out-hub", n, edges, queries, expected)

    print()
    if FAILURES:
        print(f"{len(FAILURES)} FAILURES: {FAILURES}")
        sys.exit(1)
    print("ALL TESTS PASSED")


if __name__ == "__main__":
    main()
